/**
 * Foto lanskap gunung api berlisensi bebas dari Wikimedia Commons, disimpan lokal di public/foto/gunung.
 * Hanya foto ilustrasi, bukan kondisi terkini. Lisensi dicek per berkas (CC0, domain publik, CC BY, CC BY-SA).
 * Daftar lengkap atribusi juga ada di docs/DATA.md.
 */
export type KreditFoto = { pembuat: string; lisensi: string; sumber: string; lisensiUrl?: string; posisi?: string };

export const FOTO_GUNUNG: Record<string, KreditFoto> = {
  "AWU": {
    "pembuat": "Kristianto (VSI)",
    "lisensi": "Domain publik",
    "sumber": "https://commons.wikimedia.org/wiki/File:Mount_Awu_Crater.jpg"
  },
  "BAN": {
    "pembuat": "Tom Casadevall, USGS",
    "lisensi": "Domain publik",
    "sumber": "https://commons.wikimedia.org/wiki/File:Banda_Api.jpg"
  },
  "BRO": {
    "pembuat": "Riza Nugraha",
    "lisensi": "CC BY 2.0",
    "sumber": "https://commons.wikimedia.org/wiki/File:Bromo-Semeru-Batok-Widodaren.jpg",
    "lisensiUrl": "https://creativecommons.org/licenses/by/2.0"
  },
  "DEM": {
    "pembuat": "Febi andika valendra",
    "lisensi": "CC BY-SA 4.0",
    "sumber": "https://commons.wikimedia.org/wiki/File:Gunung_dempo_(cropped).jpg",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/4.0"
  },
  "DUK": {
    "pembuat": "Grant Davey",
    "lisensi": "CC BY 2.0",
    "sumber": "https://commons.wikimedia.org/wiki/File:Mt_Dukono.jpg",
    "lisensiUrl": "https://creativecommons.org/licenses/by/2.0"
  },
  "GMK": {
    "pembuat": "A. Solihin (VSI)",
    "lisensi": "Domain publik",
    "sumber": "https://commons.wikimedia.org/wiki/File:Gamkonora.jpg"
  },
  "GML": {
    "pembuat": "Fabio Achilli",
    "lisensi": "CC BY 2.0",
    "sumber": "https://commons.wikimedia.org/wiki/File:Pulau_Ternate_and_Gamalama_Volcano_from_the_North-west_Coast_of_Pulau_Tidore_(Tidore_Island),_The_Moluccas_(Maluku)_(15199602802).jpg",
    "lisensiUrl": "https://creativecommons.org/licenses/by/2.0"
  },
  "IBU": {
    "pembuat": "Agus Karim (VSI)",
    "lisensi": "Domain publik",
    "sumber": "https://commons.wikimedia.org/wiki/File:Gunung_Ibu.jpg"
  },
  "IYA": {
    "pembuat": "Felix Dance",
    "lisensi": "CC BY 2.0",
    "sumber": "https://commons.wikimedia.org/wiki/File:Iya_(25546756414).jpg",
    "lisensiUrl": "https://creativecommons.org/licenses/by/2.0"
  },
  "KAR": {
    "pembuat": "Marwan Mohamad",
    "lisensi": "CC BY-SA 4.0",
    "sumber": "https://commons.wikimedia.org/wiki/File:Puncak_Gunung_Karangetang.jpg",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/4.0"
  },
  "KER": {
    "pembuat": "Uprising",
    "lisensi": "CC BY-SA 3.0",
    "sumber": "https://commons.wikimedia.org/wiki/File:Uprising-mount_kerinci.jpg",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/3.0",
    "posisi": "50% 40%"
  },
  "KRA": {
    "pembuat": "Adhari Arief",
    "lisensi": "CC BY-SA 4.0",
    "sumber": "https://commons.wikimedia.org/wiki/File:Anak_krakatau_sebelum_tsunami.jpg",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/4.0"
  },
  "LEW": {
    "pembuat": "Flaviana Sogen",
    "lisensi": "CC BY 4.0",
    "sumber": "https://commons.wikimedia.org/wiki/File:PADANG_KASANG_DAN_GUNUNG_LEWOTOLOK-LEMBATA_NTT.jpg",
    "lisensiUrl": "https://creativecommons.org/licenses/by/4.0",
    "posisi": "50% 70%"
  },
  "LOK": {
    "pembuat": "Heidi Soosalu",
    "lisensi": "CC BY-SA 3.0",
    "sumber": "https://commons.wikimedia.org/wiki/File:Tompaluan130910.JPG",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/3.0"
  },
  "LWK": {
    "pembuat": "A.I. van Aernsbergen, Tropenmuseum",
    "lisensi": "CC BY-SA 3.0",
    "sumber": "https://commons.wikimedia.org/wiki/File:COLLECTIE_TROPENMUSEUM_Gezicht_op_het_eiland_Konga_en_de_dubbele_vulkaan_Lewotobi_die_bestaat_uit_de_Perampuan_en_de_Laki-Laki_TMnr_60007249.jpg",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/3.0"
  },
  "MAR": {
    "pembuat": "Dody.bukittinggi",
    "lisensi": "CC BY-SA 4.0",
    "sumber": "https://commons.wikimedia.org/wiki/File:Gunung_Marapi_dalam_sensasi_Dua_Warna_(cropped).jpg",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/4.0"
  },
  "MER": {
    "pembuat": "Fahmi Widayat",
    "lisensi": "CC BY-SA 4.0",
    "sumber": "https://commons.wikimedia.org/wiki/File:Pendidikan_Karakter_Dan_Nasionalisme.jpg",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/4.0",
    "posisi": "50% 15%"
  },
  "RAN": {
    "pembuat": "Willem Rohi (VSI)",
    "lisensi": "Domain publik",
    "sumber": "https://commons.wikimedia.org/wiki/File:Anak_Ranakah.jpg"
  },
  "RAU": {
    "pembuat": "Adri45an",
    "lisensi": "CC BY-SA 4.0",
    "sumber": "https://commons.wikimedia.org/wiki/File:G.Raung%2713.jpg",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/4.0",
    "posisi": "50% 55%"
  },
  "RIN": {
    "pembuat": "Suryanata budi",
    "lisensi": "CC BY-SA 4.0",
    "sumber": "https://commons.wikimedia.org/wiki/File:KAGAGAHAN_RIJANI.jpg",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/4.0"
  },
  "SAN": {
    "pembuat": "lasthib",
    "lisensi": "CC0",
    "sumber": "https://commons.wikimedia.org/wiki/File:Pulau_sangeang.jpg",
    "lisensiUrl": "http://creativecommons.org/publicdomain/zero/1.0/deed.en"
  },
  "SIN": {
    "pembuat": "Kenrick95",
    "lisensi": "CC BY-SA 3.0",
    "sumber": "https://commons.wikimedia.org/wiki/File:Sinabung-Gundaling-20100913.JPG",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/3.0"
  },
  "SLA": {
    "pembuat": "Fajarbanyumas",
    "lisensi": "CC BY-SA 4.0",
    "sumber": "https://commons.wikimedia.org/wiki/File:Gunung_Slamet_dari_Sawah_Limpakuwus.jpg",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/4.0"
  },
  "SMR": {
    "pembuat": "Pambudiyoga",
    "lisensi": "CC BY-SA 4.0",
    "sumber": "https://commons.wikimedia.org/wiki/File:Mount_Semeru.jpg",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/4.0",
    "posisi": "50% 62%"
  },
  "SOP": {
    "pembuat": "Agus Solihin (VSI)",
    "lisensi": "Domain publik",
    "sumber": "https://commons.wikimedia.org/wiki/File:Soputan.jpg"
  },
  "SOR": {
    "pembuat": "Tom Casadevall, USGS",
    "lisensi": "Domain publik",
    "sumber": "https://commons.wikimedia.org/wiki/File:Sorikmarapi.jpg"
  },
  "TAM": {
    "pembuat": "NASA Expedition 20",
    "lisensi": "Domain publik",
    "sumber": "https://commons.wikimedia.org/wiki/File:Mount_Tambora_Volcano,_Sumbawa_Island,_Indonesia.jpg"
  }
};

export function fotoGunung(kode?: string | null): (KreditFoto & { src: string }) | null {
  const k = (kode || "").toUpperCase();
  const f = FOTO_GUNUNG[k];
  return f ? { ...f, src: `./foto/gunung/${k}.jpg` } : null;
}
