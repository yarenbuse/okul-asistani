const ZAMAN_ASIMI_MS = 600000; // 600 sn (src/cevapla.py modele_sor ile aynı)
const HATA_METNI = "Şu an cevap üretilemedi, lütfen tekrar deneyin.";
const KAYNAK_YOK_METNI = "Model kaynak belirtmedi";

const form = document.getElementById("form");
const soruKutusu = document.getElementById("soru");
const gonder = document.getElementById("gonder");
const bilgi = document.getElementById("bilgi");
const cevapKutusu = document.getElementById("cevap");
const kaynakKutusu = document.getElementById("kaynak");
const orneklerKutusu = document.getElementById("ornekler");

// Logo dosyası yoksa yer tutucu daire
const logo = document.getElementById("logo");
function logoYok() {
  logo.hidden = true;
  document.getElementById("logo-yer").hidden = false;
}
logo.addEventListener("error", logoYok);
if (logo.complete && logo.naturalWidth === 0) logoYok(); // hata betikten önce oluştuysa

let bekleniyor = false;

function mesgulYap(durum) {
  bekleniyor = durum;
  gonder.disabled = durum;
  orneklerKutusu.querySelectorAll("button").forEach((b) => (b.disabled = durum));
  gonder.textContent = durum ? "Cevap hazırlanıyor..." : "Gönder";
  bilgi.classList.remove("hata");
  bilgi.textContent = durum ? "Cevap hazırlanıyor..." : "";
}

function yaz(kutu, metin) {
  kutu.textContent = metin; // olduğu gibi, HTML yorumlanmaz
  kutu.classList.toggle("bos", !metin);
}

// Yalnızca görünüm: **...** kalın gösterilir. HTML yorumlanmaz, metnin geri kalanı aynen kalır.
function kalinYaz(kutu, metin) {
  yaz(kutu, "");
  kutu.classList.toggle("bos", !metin);
  metin.split(/\*\*(.+?)\*\*/s).forEach((parca, i) => {
    if (!parca) return;
    if (i % 2 === 0) return kutu.append(parca);
    const b = document.createElement("strong");
    b.textContent = parca;
    kutu.append(b);
  });
}

// Kart başlığı zaten "Kaynak:" olduğu için baştaki etiket tekrar yazılmaz.
// Model kaynak yazmadıysa bu açıkça belirtilir; kaynak uydurulmaz.
function kaynakYaz(v) {
  const kaynak = (v.kaynak || "").replace(/^Kaynak:\s*/, "").trim();
  if (kaynak || v.durum !== "cevap") return kalinYaz(kaynakKutusu, kaynak);
  yaz(kaynakKutusu, KAYNAK_YOK_METNI);
  kaynakKutusu.classList.add("bos");
}

async function sor(soru) {
  soru = soru.trim();
  if (!soru || bekleniyor) return;
  mesgulYap(true);
  yaz(cevapKutusu, "");
  yaz(kaynakKutusu, "");
  const iptal = new AbortController();
  const sayac = setTimeout(() => iptal.abort(), ZAMAN_ASIMI_MS);
  try {
    const r = await fetch("/api/sor", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ soru }),
      signal: iptal.signal,
    });
    const v = await r.json().catch(() => ({}));
    if (!r.ok || v.durum === "hata") throw new Error(v.hata || HATA_METNI);
    mesgulYap(false);
    kalinYaz(cevapKutusu, v.cevap);
    kaynakYaz(v);
  } catch (e) {
    mesgulYap(false);
    bilgi.classList.add("hata");
    bilgi.textContent = e.message === "Lütfen bir soru yazın." ? e.message : HATA_METNI;
  } finally {
    clearTimeout(sayac);
  }
}

form.addEventListener("submit", (e) => {
  e.preventDefault();
  sor(soruKutusu.value);
});

soruKutusu.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) form.requestSubmit();
});

fetch("/api/ornekler")
  .then((r) => r.json())
  .then((liste) => {
    for (const o of liste) {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = o.soru;
      b.addEventListener("click", () => {
        soruKutusu.value = o.soru;
        sor(o.soru);
      });
      orneklerKutusu.appendChild(b);
    }
  })
  .catch(() => {});
