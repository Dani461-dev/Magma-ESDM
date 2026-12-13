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
  },
  "AGU": {
    "pembuat": "Tiket2",
    "lisensi": "CC BY 2.0",
    "lisensiUrl": "https://creativecommons.org/licenses/by/2.0",
    "sumber": "https://commons.wikimedia.org/wiki/File%3AGunung_Agung%2C_an_active_volcano_in_Bali%2C_Indonesia%3B_January_2020.jpg"
  },
  "BAT": {
    "pembuat": "WikiSantaClaus",
    "lisensi": "CC BY 4.0",
    "lisensiUrl": "https://creativecommons.org/licenses/by/4.0",
    "sumber": "https://commons.wikimedia.org/wiki/File%3AView_Of_Mt.Batur_on_April_8th_2026.jpg"
  },
  "BOL": {
    "pembuat": "E.E. & H. Vatter",
    "lisensi": "CC BY 4.0",
    "lisensiUrl": "https://creativecommons.org/licenses/by/4.0",
    "sumber": "https://commons.wikimedia.org/wiki/File:KITLV_A1153_-_De_vulkaan_Ili_Boleng_op_Poelau_Adonara,_KITLV_158785.tiff"
  },
  "CER": {
    "pembuat": "Achmad Hikam",
    "lisensi": "CC BY-SA 4.0",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/4.0",
    "sumber": "https://commons.wikimedia.org/wiki/File%3AView_of_Ciremai_Mount_from_Kuningan.jpg"
  },
  "COL": {
    "pembuat": "Volcanological Survey of Indonesia",
    "lisensi": "Public domain",
    "sumber": "https://commons.wikimedia.org/wiki/File%3AA_broad_ash_plume_rises_above_Colo_volcano_on_the_island_of_Una-Una_during_the_powerful_1983_eruption.jpg"
  },
  "DIE": {
    "pembuat": "Sumarma Hamidi (Volcanological Survey of Indonesia)",
    "lisensi": "Public domain",
    "sumber": "https://commons.wikimedia.org/wiki/File%3ADieng_volcanic_complex.jpg"
  },
  "EBU": {
    "pembuat": "a_rabin",
    "lisensi": "CC BY 2.0",
    "lisensiUrl": "https://creativecommons.org/licenses/by/2.0",
    "sumber": "https://commons.wikimedia.org/wiki/File%3AEbulobo_%282282668377%29.jpg"
  },
  "EGO": {
    "pembuat": "CarlOttersen",
    "lisensi": "CC BY-SA 4.0",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/4.0",
    "sumber": "https://commons.wikimedia.org/wiki/File%3AGunung_Egon.jpg"
  },
  "GAL": {
    "pembuat": "Tidak diketahui",
    "lisensi": "Public domain",
    "sumber": "https://commons.wikimedia.org/wiki/File%3AGalunggung_eruption_1982.jpeg"
  },
  "GED": {
    "pembuat": "Afrogindahood",
    "lisensi": "CC BY-SA 3.0",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/3.0",
    "sumber": "https://commons.wikimedia.org/wiki/File%3AMount_Gede_01.jpg"
  },
  "GUN": {
    "pembuat": "Afrogindahood",
    "lisensi": "CC BY-SA 4.0",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/4.0",
    "sumber": "https://commons.wikimedia.org/wiki/File%3AGuntur_Tarogong_Kaler.jpg"
  },
  "HOB": {
    "pembuat": "A.I. van Aernsbergen S.J (Fotograaf/photographer).",
    "lisensi": "CC BY-SA 3.0",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/3.0",
    "sumber": "https://commons.wikimedia.org/wiki/File%3ACOLLECTIE_TROPENMUSEUM_Gezicht_op_het_eiland_Konga_en_de_dubbele_vulkaan_Lewotobi_die_bestaat_uit_de_Perampuan_en_de_Laki-Laki_TMnr_60007249.jpg"
  },
  "IJE": {
    "pembuat": "Sémhur (talk)",
    "lisensi": "CC BY-SA 4.0",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/4.0",
    "sumber": "https://commons.wikimedia.org/wiki/File%3ASulfur_mining_in_Kawah_Ijen_-_Indonesia_-_20110608.jpg"
  },
  "KAB": {
    "pembuat": "Setiadarma (Volcanological Survey of Indonesia)",
    "lisensi": "Public domain",
    "sumber": "https://commons.wikimedia.org/wiki/File%3AGunung_Kaba.jpg"
  },
  "KIE": {
    "pembuat": "Sumaryono (Volcanological Survey of Indonesia)",
    "lisensi": "Public domain",
    "sumber": "https://commons.wikimedia.org/wiki/File%3AMakian_volcano.jpg"
  },
  "KLD": {
    "pembuat": "Tidak diketahui",
    "lisensi": "Public domain",
    "sumber": "https://commons.wikimedia.org/wiki/File%3AKelut.jpg"
  },
  "KLM": {
    "pembuat": "LukeTriton",
    "lisensi": "CC BY-SA 4.0",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/4.0",
    "sumber": "https://commons.wikimedia.org/wiki/File%3AKelimutu_Crater_Lake.jpg"
  },
  "LAM": {
    "pembuat": "Tom Casadevall, U.S. Geological Survey",
    "lisensi": "Public domain",
    "sumber": "https://commons.wikimedia.org/wiki/File%3ALamongan.jpg"
  },
  "LIK": {
    "pembuat": "Serenade",
    "lisensi": "CC BY-SA 3.0",
    "lisensiUrl": "http://creativecommons.org/licenses/by-sa/3.0/",
    "sumber": "https://commons.wikimedia.org/wiki/File%3AFlores_Bajawa_red_lakes.jpg"
  },
  "LWP": {
    "pembuat": "A.I. van Aernsbergen S.J (Fotograaf/photographer).",
    "lisensi": "CC BY-SA 3.0",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/3.0",
    "sumber": "https://commons.wikimedia.org/wiki/File%3ACOLLECTIE_TROPENMUSEUM_Gezicht_op_het_eiland_Konga_en_de_dubbele_vulkaan_Lewotobi_die_bestaat_uit_de_Perampuan_en_de_Laki-Laki_TMnr_60007249.jpg"
  },
  "MAH": {
    "pembuat": "Voigt-rv",
    "lisensi": "CC BY-SA 4.0",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/4.0",
    "sumber": "https://commons.wikimedia.org/wiki/File%3AMahawu.JPG"
  },
  "PAP": {
    "pembuat": "No machine-readable author provided. Hullie assumed (based on copyright claims).",
    "lisensi": "CC BY-SA 2.5",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/2.5",
    "sumber": "https://commons.wikimedia.org/wiki/File%3AIndonesia_-_papandayan_4.jpg"
  },
  "PEU": {
    "pembuat": "Sumarma Hamidi (Volcanological Survey of Indonesia)",
    "lisensi": "Public domain",
    "sumber": "https://commons.wikimedia.org/wiki/File%3APeuet_Sague.jpg"
  },
  "RIE": {
    "pembuat": "Felix Dance",
    "lisensi": "CC BY 2.0",
    "lisensiUrl": "https://creativecommons.org/licenses/by/2.0",
    "sumber": "https://commons.wikimedia.org/wiki/File%3AInerie_%2825528630454%29.jpg"
  },
  "ROK": {
    "pembuat": "NASA Earth Observatory image by Jesse Allen and Robert Simmon, using EO-1 ALI data from the NASA EO-1 team. Caption by Robert Simmon.",
    "lisensi": "Public domain",
    "sumber": "https://commons.wikimedia.org/wiki/File%3APaluweh2013labeled.jpg"
  },
  "RUA": {
    "pembuat": "Ariefrahman",
    "lisensi": "CC BY-SA 4.0",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/4.0",
    "sumber": "https://commons.wikimedia.org/wiki/File%3AWanua_Ruang_-_Tagulandang.JPG"
  },
  "SAL": {
    "pembuat": "Muhammad Rusdi",
    "lisensi": "CC BY-SA 4.0",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/4.0",
    "sumber": "https://commons.wikimedia.org/wiki/File%3AMT._SALAK_-_INDONESIA_-_2019.jpg"
  },
  "SBG": {
    "pembuat": "CEphoto, Uwe Aranas",
    "lisensi": "CC BY-SA 3.0",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/3.0",
    "sumber": "https://commons.wikimedia.org/wiki/File%3AIndonesia_Mount-Sumbing-volcano-01.jpg"
  },
  "SEU": {
    "pembuat": "Smithsonian Institution",
    "lisensi": "Public domain",
    "sumber": "https://commons.wikimedia.org/wiki/File%3ASeulawaih_Agam.jpg"
  },
  "SIR": {
    "pembuat": "Tidak diketahui",
    "lisensi": "CC BY-SA 2.5",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/2.5",
    "sumber": "https://commons.wikimedia.org/wiki/File%3AMount_Sirung%2C_Indonesia.jpg"
  },
  "SUN": {
    "pembuat": "Apri DAV",
    "lisensi": "CC BY-SA 4.0",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/4.0",
    "sumber": "https://commons.wikimedia.org/wiki/File%3AMount_Sindoro_view_from_Kejajar_Wonosobo.jpg"
  },
  "TAL": {
    "pembuat": "MichaelJLowe",
    "lisensi": "CC BY-SA 2.5",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/2.5",
    "sumber": "https://commons.wikimedia.org/wiki/File%3AMount_Talang.JPG"
  },
  "TAN": {
    "pembuat": "MichaelJLowe",
    "lisensi": "CC BY-SA 2.5",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/2.5",
    "sumber": "https://commons.wikimedia.org/wiki/File%3ATandikat-Singgalang.jpg"
  },
  "TAR": {
    "pembuat": "NASA",
    "lisensi": "Public domain",
    "sumber": "https://commons.wikimedia.org/wiki/File%3AAsh_Plume_from_Batu_Tara_2010-03-15.jpg"
  },
  "TEL": {
    "pembuat": "Cahya Patria (Centre of Volcanology &amp; Geological Hazard Mitigation, Volcanological Survey of Indonesia)",
    "lisensi": "Public domain",
    "sumber": "https://commons.wikimedia.org/wiki/File%3ABur_ni_Telong.jpg"
  },
  "TGK": {
    "pembuat": "Lip Kee Yap",
    "lisensi": "CC BY-SA 2.0",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/2.0",
    "sumber": "https://commons.wikimedia.org/wiki/File%3ATangkoko_National_Park%2C_North_Sulawesi%2C_Indonesia.jpg"
  },
  "TPR": {
    "pembuat": "Vivi Lestari",
    "lisensi": "CC BY-SA 4.0",
    "lisensiUrl": "https://creativecommons.org/licenses/by-sa/4.0",
    "sumber": "https://commons.wikimedia.org/wiki/File%3ATangkuban_Prahu.jpg"
  },
  "WEL": {
    "pembuat": "Harris Frilingga K",
    "lisensi": "Attribution",
    "sumber": "https://commons.wikimedia.org/wiki/File%3AArjuno-Welirang_from_Mount_Penanggungan_by_Harris_Frilingga_K.jpg"
  },
  "WUR": {
    "pembuat": "K. Sumaryano, (Volcanological Survey of Indonesia)",
    "lisensi": "Public domain",
    "sumber": "https://commons.wikimedia.org/wiki/File%3AWurlali_cropped.jpg"
  },
};

export function fotoGunung(kode?: string | null): (KreditFoto & { src: string }) | null {
  const k = (kode || "").toUpperCase();
  const f = FOTO_GUNUNG[k];
  return f ? { ...f, src: `./foto/gunung/${k}.jpg` } : null;
}
