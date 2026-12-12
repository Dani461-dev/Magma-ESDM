from __future__ import annotations

import xml.etree.ElementTree as ET
from typing import Any


def _strip_ns(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def _children(element: ET.Element) -> dict[str, list[ET.Element]]:
    grouped: dict[str, list[ET.Element]] = {}
    for child in list(element):
        grouped.setdefault(_strip_ns(child.tag), []).append(child)
    return grouped


def _text(element: ET.Element | None) -> str | None:
    if element is None:
        return None
    value = (element.text or "").strip()
    return value or None


def _first(grouped: dict[str, list[ET.Element]], name: str) -> str | None:
    entries = grouped.get(name)
    return _text(entries[0]) if entries else None


def _swap_coord(value: str) -> list[float] | None:
    parts = [p.strip() for p in value.split(",")]
    if len(parts) != 2:
        return None
    try:
        lat, lon = float(parts[0]), float(parts[1])
    except ValueError:
        return None
    return [lon, lat]


def _parse_area(element: ET.Element) -> dict[str, Any]:
    grouped = _children(element)
    polygons: list[list[list[float]]] = []
    for polygon in grouped.get("polygon", []):
        points: list[list[float]] = []
        for pair in (polygon.text or "").split():
            coord = _swap_coord(pair)
            if coord is not None:
                points.append(coord)
        if points:
            polygons.append(points)

    circles: list[dict[str, Any]] = []
    for circle in grouped.get("circle", []):
        raw = (circle.text or "").split()
        if not raw:
            continue
        coord = _swap_coord(raw[0])
        if coord is None:
            continue
        radius = None
        if len(raw) > 1:
            try:
                radius = float(raw[1])
            except ValueError:
                radius = None
        circles.append({"center": coord, "radius": radius, "radiusUnit": "km"})

    return {
        "areaDesc": _first(grouped, "areaDesc"),
        "polygons": polygons,
        "circles": circles,
        "note": "Koordinat diubah dari 'lat,lon' (CAP) menjadi [lon,lat].",
    }


def parse_feed(xml_text: str) -> list[dict[str, Any]]:
    root = ET.fromstring(xml_text)
    entries: list[dict[str, Any]] = []
    for entry in list(root):
        if _strip_ns(entry.tag) != "entry":
            continue
        grouped = _children(entry)
        entry_id = _first(grouped, "id") or ""
        link = None
        for link_element in grouped.get("link", []):
            href = link_element.attrib.get("href")
            if href:
                link = href
                break
        kind = None
        ref = None
        if ":ven:" in entry_id:
            kind, ref = "VEN", entry_id.split(":ven:", 1)[1]
        elif ":vona:" in entry_id:
            kind, ref = "VONA", entry_id.split(":vona:", 1)[1]
        entries.append(
            {
                "id": entry_id,
                "kind": kind,
                "ref": ref,
                "title": _first(grouped, "title"),
                "updated": _first(grouped, "updated"),
                "published": _first(grouped, "published"),
                "summary": _first(grouped, "summary"),
                "link": link,
            }
        )
    return entries


def parse_cap(xml_text: str) -> dict[str, Any]:
    root = ET.fromstring(xml_text)
    grouped = _children(root)
    infos: list[dict[str, Any]] = []
    for info in grouped.get("info", []):
        info_groups = _children(info)
        areas = [_parse_area(area) for area in info_groups.get("area", [])]
        infos.append(
            {
                "language": _first(info_groups, "language"),
                "category": [_text(item) for item in info_groups.get("category", [])],
                "event": _first(info_groups, "event"),
                "responseType": [_text(item) for item in info_groups.get("responseType", [])],
                "urgency": _first(info_groups, "urgency"),
                "severity": _first(info_groups, "severity"),
                "certainty": _first(info_groups, "certainty"),
                "effective": _first(info_groups, "effective"),
                "onset": _first(info_groups, "onset"),
                "expires": _first(info_groups, "expires"),
                "senderName": _first(info_groups, "senderName"),
                "headline": _first(info_groups, "headline"),
                "description": _first(info_groups, "description"),
                "instruction": _first(info_groups, "instruction"),
                "web": _first(info_groups, "web"),
                "contact": _first(info_groups, "contact"),
                "areas": areas,
            }
        )

    return {
        "identifier": _first(grouped, "identifier"),
        "sender": _first(grouped, "sender"),
        "sent": _first(grouped, "sent"),
        "status": _first(grouped, "status"),
        "msgType": _first(grouped, "msgType"),
        "source": _first(grouped, "source"),
        "scope": _first(grouped, "scope"),
        "references": _first(grouped, "references"),
        "infos": infos,
        "note": "Lensa hanya membaca CAP; tidak menerbitkan ulang peringatan.",
    }
