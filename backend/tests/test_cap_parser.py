from app.services.cap_parser import parse_cap, parse_feed

FEED = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <id>urn:magma:cap:feed</id>
  <title>MAGMA</title>
  <entry>
    <id>urn:magma:ven:f7961fbd-c1f7-4134-b21d-d322a5ebe55e</id>
    <title>Ibu — Volcanic Eruption</title>
    <updated>2026-12-11T23:40:00+09:00</updated>
    <link rel="alternate" href="https://example.test/ven/1"/>
    <summary>Erupsi terekam.</summary>
  </entry>
</feed>
"""

CAP = """<?xml version="1.0" encoding="UTF-8"?>
<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2">
  <identifier>urn:magma:ven:1</identifier>
  <sender>PVMBG</sender>
  <sent>2026-12-11T22:00:00+07:00</sent>
  <status>Actual</status>
  <msgType>Alert</msgType>
  <info>
    <event>Volcanic Eruption</event>
    <severity>Severe</severity>
    <urgency>Immediate</urgency>
    <certainty>Observed</certainty>
    <headline>Erupsi Gunung Ibu</headline>
    <description>Abu vulkanik teramati.</description>
    <instruction>Hindari radius 3 km.</instruction>
    <area>
      <areaDesc>Ibu</areaDesc>
      <polygon>1.5,127.5 1.6,127.6 1.5,127.7</polygon>
      <circle>1.5,127.5 3.0</circle>
    </area>
  </info>
</alert>
"""


def test_parse_feed_extracts_kind_and_ref():
    entries = parse_feed(FEED)
    assert len(entries) == 1
    entry = entries[0]
    assert entry["kind"] == "VEN"
    assert entry["ref"] == "f7961fbd-c1f7-4134-b21d-d322a5ebe55e"
    assert entry["title"].startswith("Ibu")


def test_parse_cap_swaps_lat_lon_to_lon_lat():
    parsed = parse_cap(CAP)
    assert parsed["identifier"] == "urn:magma:ven:1"
    assert parsed["sender"] == "PVMBG"
    assert len(parsed["infos"]) == 1
    area = parsed["infos"][0]["areas"][0]
    # polygon input "1.5,127.5" -> [lon, lat] = [127.5, 1.5]
    assert area["polygons"][0][0] == [127.5, 1.5]
    assert area["circles"][0]["center"] == [127.5, 1.5]
    assert area["circles"][0]["radius"] == 3.0
