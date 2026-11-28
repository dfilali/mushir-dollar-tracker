import csv
import json
import re
import time
import unicodedata
import urllib.request
from bs4 import BeautifulSoup
from datetime import datetime, date
from pathlib import Path

# ============================================================
# CONFIGURATION
# ============================================================
CHANNELS = ["suqalmushir", "lydollar"]
START_DATE = date(2025, 11, 1)
END_DATE = date.today()

OUTPUT_DIR = Path("resultats_mushir")
OUTPUT_DIR.mkdir(exist_ok=True)

# ============================================================
# EXTRACTION & NORMALISATION
# ============================================================
ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩٫٬", "0123456789..")
NUMBER_RE = re.compile(r"\d{1,2}(?:[.,]\d{1,3})?")

def normalize_text(text):
    if not text:
        return ""
    text = text.translate(ARABIC_DIGITS)
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("\u200f", " ").replace("\u200e", " ")
    return re.sub(r"\s+", " ", text).strip()

def find_rate(text, keywords):
    for keyword in keywords:
        pattern = re.compile(keyword + r"[^0-9]{0,45}(" + NUMBER_RE.pattern + ")", re.IGNORECASE)
        match = pattern.search(text)
        if match:
            try:
                val = float(match.group(1).replace(",", "."))
                if 3.0 <= val <= 25.0:
                    return val
            except ValueError:
                pass
    return None

CASH_KEYWORDS = [r"دولار\s*كاش", r"الدولار\s*كاش", r"نقدي", r"السوق\s*الموازي", r"كاش"]
CHEQUE_KEYWORDS = [r"دولار\s*صك", r"الدولار\s*صك", r"صك", r"شيك", r"الشيكات"]
TURKEY_KEYWORDS = [r"حوالة\s*تركيا", r"تحويل\s*تركيا", r"تركيا", r"توركيا"]

def extract_rates(raw_text):
    text = normalize_text(raw_text)

    # Ignorer les articles de presse externes sans tableau de cours
    if "almashhadlibya.com" in text and "اخر تحديث" not in text and "الدولار=" not in text and "الدولار =" not in text:
        return {"usd_cash": None, "usd_cheque": None, "turkey_transfer": None}
    if "منظومة حجز الدولار" in text:
        return {"usd_cash": None, "usd_cheque": None, "turkey_transfer": None}

    # 1. USD Cash
    cash = None
    # Format explicite avec égal : الدولار=10.92 ou دولار =10.24
    m_cash = re.search(r"(?:^|[^\w])(?:الدولار|دولار)\s*(?:طرابلس)?\s*[:=]\s*(\d{1,2}[.:]\d{2,3})", text)
    if m_cash:
        try:
            val = float(m_cash.group(1).replace(":", ".").replace(",", "."))
            if 3.0 <= val <= 18.0:
                cash = val
        except ValueError:
            pass

    if cash is None:
        val = find_rate(text, CASH_KEYWORDS)
        if val and 3.0 <= val <= 18.0:
            cash = val

    # 2. USD Cheque
    cheque = None
    m_cheque = re.search(r"(?:^|[^\w])(?:الصك|صك|دولار بشيك|شيك)\s*[:=]?\s*(\d{1,2}[.:]\d{2,3})", text)
    if m_cheque:
        try:
            val = float(m_cheque.group(1).replace(":", ".").replace(",", "."))
            if 3.0 <= val <= 18.0:
                cheque = val
        except ValueError:
            pass

    if cheque is None:
        val = find_rate(text, CHEQUE_KEYWORDS)
        if val and 3.0 <= val <= 18.0:
            cheque = val

    # 3. Virement Turquie
    turkey = None
    m_turkey = re.search(r"(?:^|[^\w])(?:تركيا|حوالة\s*تركيا|توركيا)\s*[:=]?\s*(\d{1,2}[.:]\d{2,3})", text)
    if m_turkey:
        try:
            val = float(m_turkey.group(1).replace(":", ".").replace(",", "."))
            if 3.0 <= val <= 18.0:
                turkey = val
        except ValueError:
            pass

    if turkey is None:
        val = find_rate(text, TURKEY_KEYWORDS)
        if val and 3.0 <= val <= 18.0:
            turkey = val

    return {
        "usd_cash": cash,
        "usd_cheque": cheque,
        "turkey_transfer": turkey,
    }

# ============================================================
# SCRAPING WEB (SANS CLÉ API)
# ============================================================
def fetch_messages_page(channel, before_id=None):
    url = f"https://t.me/s/{channel}"
    if before_id:
        url += f"?before={before_id}"

    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return resp.read().decode("utf-8")

def scrape_channel(channel):
    print(f"\n--- Scraping de @{channel} ---")
    extracted = []
    raw_messages = []
    seen_ids = set()
    before_id = None
    stop = False

    while not stop:
        try:
            html = fetch_messages_page(channel, before_id)
        except Exception as e:
            print(f"Erreur lors de la requête sur @{channel} : {e}")
            break

        soup = BeautifulSoup(html, "html.parser")
        message_divs = soup.find_all("div", class_="tgme_widget_message")

        if not message_divs:
            break

        current_page_ids = []
        for div in reversed(message_divs):
            post_attr = div.get("data-post", "")
            if "/" not in post_attr:
                continue
            msg_id = int(post_attr.split("/")[-1])
            if msg_id in seen_ids:
                continue
            seen_ids.add(msg_id)
            current_page_ids.append(msg_id)

            time_tag = div.find("time", class_="time")
            if not time_tag or not time_tag.get("datetime"):
                continue
            msg_dt = datetime.fromisoformat(time_tag["datetime"].replace("Z", "+00:00"))
            msg_date = msg_dt.date()

            if msg_date < START_DATE:
                stop = True
                break
            if msg_date > END_DATE:
                continue

            text_div = div.find("div", class_="tgme_widget_message_text")
            text = text_div.get_text(separator=" ") if text_div else ""
            post_url = f"https://t.me/{channel}/{msg_id}"

            raw_messages.append({
                "channel": channel,
                "message_id": msg_id,
                "date": msg_dt.isoformat(),
                "text": text,
                "url": post_url
            })

            rates = extract_rates(text)
            if any(v is not None for v in rates.values()):
                extracted.append({
                    "date": msg_dt.strftime("%Y-%m-%d"),
                    "time_utc": msg_dt.strftime("%H:%M:%S"),
                    "channel": channel,
                    "message_id": msg_id,
                    "usd_cash": rates["usd_cash"],
                    "usd_cheque": rates["usd_cheque"],
                    "turkey_transfer": rates["turkey_transfer"],
                    "source_url": post_url,
                    "original_text": text,
                })

        if not current_page_ids:
            break

        before_id = min(current_page_ids)
        print(f"@{channel} : {len(seen_ids)} messages inspectés | {len(extracted)} cours extraits...")
        time.sleep(1.5)

    return extracted, raw_messages

def main():
    print(f"Scraping multi-canaux : {', '.join(['@' + c for c in CHANNELS])}")
    print(f"Période : {START_DATE} -> {END_DATE}")

    all_extracted = []
    all_raw = []

    for ch in CHANNELS:
        ch_extracted, ch_raw = scrape_channel(ch)
        all_extracted.extend(ch_extracted)
        all_raw.extend(ch_raw)

    if not all_extracted:
        print("⚠️ Aucun cours récupéré.")
        return

    # Tri chronologique global
    all_extracted.sort(key=lambda r: (r["date"], r["time_utc"]))

    csv_path = OUTPUT_DIR / "cours_dollar_mushir.csv"
    columns = [
        "date", "time_utc", "channel", "message_id", "usd_cash",
        "usd_cheque", "turkey_transfer", "source_url", "original_text"
    ]
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(all_extracted)

    json_path = OUTPUT_DIR / "messages_bruts.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(all_raw, f, ensure_ascii=False, indent=2)

    print(f"\n========== TERMINÉ ==========")
    print(f"Total cours extraits : {len(all_extracted)}")
    print(f"Dates couvertes : {all_extracted[0]['date']} -> {all_extracted[-1]['date']}")
    print(f"CSV généré dans : {csv_path}")

    # Mise à jour automatique du graphique HTML
    try:
        import plot_cours
        import shutil
        records = plot_cours.load_data()
        plot_cours.generate_interactive_html(records)
        plot_cours.generate_matplotlib_plot(records)
        shutil.copy("resultats_mushir/evolution_cours.html", "index.html")
        shutil.copy("resultats_mushir/evolution_cours.html", "resultats_mushir/index.html")
        print("✅ Graphique d'évolution HTML mis à jour !")
    except Exception as err:
        print(f"⚠️ Erreur lors de la mise à jour du graphique : {err}")

if __name__ == "__main__":
    main()
