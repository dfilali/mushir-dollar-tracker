import csv
import json
import re
from datetime import datetime
from pathlib import Path

OUTPUT_DIR = Path("resultats_mushir")
CSV_PATH = OUTPUT_DIR / "cours_dollar_mushir.csv"

def extract_cash_fallback(text):
    """Extrait le cours cash à partir du texte si la colonne était vide."""
    if not text:
        return None
    m = re.search(r"(?:^|[^\w])(?:الدولار|دولار)\s*(?:طرابلس)?\s*[:=]?\s*(\d{1,2}[.:]\d{2,3})", text)
    if m:
        raw = m.group(1).replace(":", ".").replace(",", ".")
        try:
            val = float(raw)
            if 3.0 <= val <= 25.0:
                return val
        except ValueError:
            pass
    return None

def load_data():
    if not CSV_PATH.exists():
        raise FileNotFoundError(f"Fichier introuvable : {CSV_PATH}")

    data = []
    with open(CSV_PATH, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            dt_str = f"{row['date']} {row['time_utc']}"
            try:
                dt = datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S")
            except Exception:
                continue

            cheque = float(row["usd_cheque"]) if row.get("usd_cheque") else None
            turkey = float(row["turkey_transfer"]) if row.get("turkey_transfer") else None

            cash = None
            if row.get("usd_cash"):
                try:
                    cash = float(row["usd_cash"])
                    if cash > 15.0:  # filtre les dates erronées
                        cash = None
                except ValueError:
                    pass

            if cash is None:
                cash = extract_cash_fallback(row.get("original_text", ""))

            channel = row.get("channel", "suqalmushir")

            data.append({
                "datetime": dt_str,
                "date": row["date"],
                "channel": channel,
                "timestamp": dt.timestamp(),
                "usd_cash": cash,
                "usd_cheque": cheque,
                "turkey_transfer": turkey,
            })

    data.sort(key=lambda x: x["timestamp"])
    return data

def generate_interactive_html(data):
    """Génère une page web interactive avec Chart.js et filtre par période."""
    if not data:
        print("⚠️ Aucune donnée à afficher.")
        return

    dates = [d["date"] for d in data]
    min_date = min(dates)
    max_date = max(dates)

    json_data = json.dumps(data, ensure_ascii=False)

    html_content = f"""<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Évolution des Cours du Dollar - Suq Al-Mushir</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * {{
            box-sizing: border-box;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            margin: 0;
            padding: 24px;
            background-color: #0b1120;
            color: #f8fafc;
        }}
        .container {{
            max-width: 1250px;
            margin: 0 auto;
            background: #1e293b;
            padding: 28px;
            border-radius: 16px;
            box-shadow: 0 12px 30px rgba(0,0,0,0.4);
            border: 1px solid #334155;
        }}
        .header {{
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            flex-wrap: wrap;
            gap: 12px;
            margin-bottom: 24px;
            border-bottom: 1px solid #334155;
            padding-bottom: 18px;
        }}
        h1 {{
            margin: 0;
            font-size: 24px;
            color: #38bdf8;
            font-weight: 700;
        }}
        .subtitle {{
            color: #94a3b8;
            margin-top: 6px;
            font-size: 14px;
        }}
        .badge {{
            background: #0284c7;
            color: #fff;
            padding: 4px 12px;
            border-radius: 9999px;
            font-size: 12px;
            font-weight: 600;
        }}
        /* BARRE DE FILTRES */
        .filter-section {{
            background: #0f172a;
            border: 1px solid #334155;
            border-radius: 12px;
            padding: 18px 20px;
            margin-bottom: 24px;
            display: flex;
            flex-direction: column;
            gap: 14px;
        }}
        .filter-row {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 14px;
        }}
        .preset-buttons {{
            display: flex;
            gap: 8px;
            flex-wrap: wrap;
        }}
        .btn-preset {{
            background: #1e293b;
            color: #cbd5e1;
            border: 1px solid #475569;
            padding: 8px 14px;
            border-radius: 8px;
            font-size: 13px;
            font-weight: 500;
            cursor: pointer;
            transition: all 0.2s;
        }}
        .btn-preset:hover {{
            background: #334155;
            color: #fff;
            border-color: #38bdf8;
        }}
        .btn-preset.active {{
            background: #0284c7;
            color: #fff;
            border-color: #38bdf8;
            box-shadow: 0 0 10px rgba(2, 132, 199, 0.4);
        }}
        .custom-range {{
            display: flex;
            align-items: center;
            gap: 10px;
            flex-wrap: wrap;
        }}
        .custom-range label {{
            font-size: 13px;
            color: #94a3b8;
            font-weight: 500;
        }}
        .custom-range input[type="date"] {{
            background: #1e293b;
            color: #f8fafc;
            border: 1px solid #475569;
            padding: 7px 12px;
            border-radius: 8px;
            font-size: 13px;
            outline: none;
        }}
        .custom-range input[type="date"]:focus {{
            border-color: #38bdf8;
        }}
        .btn-action {{
            background: #38bdf8;
            color: #0f172a;
            border: none;
            padding: 8px 16px;
            border-radius: 8px;
            font-size: 13px;
            font-weight: 600;
            cursor: pointer;
            transition: background 0.2s;
        }}
        .btn-action:hover {{
            background: #7dd3fc;
        }}
        .btn-reset {{
            background: #334155;
            color: #e2e8f0;
            border: none;
            padding: 8px 14px;
            border-radius: 8px;
            font-size: 13px;
            cursor: pointer;
        }}
        .btn-reset:hover {{
            background: #475569;
        }}
        .period-info {{
            font-size: 12px;
            color: #64748b;
        }}
        /* ZONE GRAPHIQUE */
        .chart-box {{
            position: relative;
            height: 520px;
            width: 100%;
        }}
        /* CARTES DE STATISTIQUES */
        .stats {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
            gap: 16px;
            margin-top: 24px;
        }}
        .stat-card {{
            background: #0f172a;
            padding: 16px 20px;
            border-radius: 10px;
            border-left: 4px solid #38bdf8;
            border-top: 1px solid #334155;
            border-right: 1px solid #334155;
            border-bottom: 1px solid #334155;
        }}
        .stat-card h3 {{
            margin: 0 0 8px 0;
            font-size: 13px;
            color: #94a3b8;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}
        .stat-card .val {{
            font-size: 26px;
            font-weight: 700;
            color: #f1f5f9;
        }}
        .stat-card .sub-vals {{
            margin-top: 8px;
            font-size: 12px;
            color: #64748b;
            display: flex;
            justify-content: space-between;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <div>
                <h1>📈 Évolution du Cours du Dollar (سوق المشير - Tripoli)</h1>
                <div class="subtitle">Historique Telegram public @suqalmushir mis à jour en temps réel</div>
            </div>
            <div class="badge" id="points-count">... points</div>
        </div>

        <!-- BARRE DE FILTRE PAR PÉRIODE -->
        <div class="filter-section">
            <div class="filter-row">
                <div class="preset-buttons">
                    <button class="btn-preset" data-days="7">7 Jours</button>
                    <button class="btn-preset active" data-days="30">1 Mois</button>
                    <button class="btn-preset" data-days="90">3 Mois</button>
                    <button class="btn-preset" data-days="180">6 Mois</button>
                    <button class="btn-preset" data-days="365">1 An</button>
                    <button class="btn-preset" data-days="all">Tout l'historique</button>
                </div>

                <div class="custom-range">
                    <label for="date-from">Du :</label>
                    <input type="date" id="date-from" value="{min_date}" min="{min_date}" max="{max_date}">
                    <label for="date-to">Au :</label>
                    <input type="date" id="date-to" value="{max_date}" min="{min_date}" max="{max_date}">
                    <button class="btn-action" id="btn-apply">Appliquer</button>
                    <button class="btn-reset" id="btn-reset">Réinitialiser</button>
                </div>
            </div>
            <div class="period-info" id="period-display">Affichage de tout l'historique</div>
        </div>

        <!-- GRAPHIQUE -->
        <div class="chart-box">
            <canvas id="rateChart"></canvas>
        </div>

        <!-- CARTES STATISTIQUES -->
        <div class="stats">
            <div class="stat-card" style="border-left-color: #22c55e;">
                <h3>Dollar Cash (كاش)</h3>
                <div class="val" id="last-cash">-</div>
                <div class="sub-vals">
                    <span id="min-cash">Min : -</span>
                    <span id="max-cash">Max : -</span>
                </div>
            </div>
            <div class="stat-card" style="border-left-color: #38bdf8;">
                <h3>Dollar Chèque (صك)</h3>
                <div class="val" id="last-cheque">-</div>
                <div class="sub-vals">
                    <span id="min-cheque">Min : -</span>
                    <span id="max-cheque">Max : -</span>
                </div>
            </div>
            <div class="stat-card" style="border-left-color: #f59e0b;">
                <h3>Virement Turquie (تركيا)</h3>
                <div class="val" id="last-turkey">-</div>
                <div class="sub-vals">
                    <span id="min-turkey">Min : -</span>
                    <span id="max-turkey">Max : -</span>
                </div>
            </div>
        </div>
    </div>

    <script>
        const RAW_DATA = {json_data};
        const minOverallDate = "{min_date}";
        const maxOverallDate = "{max_date}";

        let chartInstance = null;

        function getStats(arr) {{
            const valid = arr.filter(v => v !== null && v !== undefined && !isNaN(v));
            if (valid.length === 0) return {{ last: "N/A", min: "N/A", max: "N/A" }};
            return {{
                last: valid[valid.length - 1].toFixed(2) + " LYD",
                min: "Min : " + Math.min(...valid).toFixed(2) + " LYD",
                max: "Max : " + Math.max(...valid).toFixed(2) + " LYD"
            }};
        }}

        function renderChart(filteredData) {{
            const labels = filteredData.map(d => d.datetime);
            const cashData = filteredData.map(d => d.usd_cash);
            const chequeData = filteredData.map(d => d.usd_cheque);
            const turkeyData = filteredData.map(d => d.turkey_transfer);

            // Mise à jour des cartes statistiques
            const cashStats = getStats(cashData);
            document.getElementById("last-cash").innerText = cashStats.last;
            document.getElementById("min-cash").innerText = cashStats.min;
            document.getElementById("max-cash").innerText = cashStats.max;

            const chequeStats = getStats(chequeData);
            document.getElementById("last-cheque").innerText = chequeStats.last;
            document.getElementById("min-cheque").innerText = chequeStats.min;
            document.getElementById("max-cheque").innerText = chequeStats.max;

            const turkeyStats = getStats(turkeyData);
            document.getElementById("last-turkey").innerText = turkeyStats.last;
            document.getElementById("min-turkey").innerText = turkeyStats.min;
            document.getElementById("max-turkey").innerText = turkeyStats.max;

            document.getElementById("points-count").innerText = filteredData.length + " points affichés";

            if (chartInstance) {{
                chartInstance.data.labels = labels;
                chartInstance.data.datasets[0].data = cashData;
                chartInstance.data.datasets[1].data = chequeData;
                chartInstance.data.datasets[2].data = turkeyData;
                chartInstance.update();
                return;
            }}

            const ctx = document.getElementById('rateChart').getContext('2d');
            chartInstance = new Chart(ctx, {{
                type: 'line',
                data: {{
                    labels: labels,
                    datasets: [
                        {{
                            label: 'Dollar Cash (دولار كاش)',
                            data: cashData,
                            borderColor: '#22c55e',
                            backgroundColor: 'rgba(34, 197, 94, 0.08)',
                            borderWidth: 2.5,
                            pointRadius: labels.length > 100 ? 2 : 4,
                            pointHoverRadius: 6,
                            tension: 0.15,
                            spanGaps: true,
                            hidden: false
                        }},
                        {{
                            label: 'Dollar Chèque (دولار صك)',
                            data: chequeData,
                            borderColor: '#38bdf8',
                            backgroundColor: 'rgba(56, 189, 248, 0.08)',
                            borderWidth: 2.5,
                            pointRadius: labels.length > 100 ? 2 : 4,
                            pointHoverRadius: 6,
                            tension: 0.15,
                            spanGaps: true,
                            hidden: true
                        }},
                        {{
                            label: 'Virement Turquie (حوالة تركيا)',
                            data: turkeyData,
                            borderColor: '#f59e0b',
                            backgroundColor: 'rgba(245, 158, 11, 0.08)',
                            borderWidth: 2,
                            pointRadius: labels.length > 100 ? 2 : 4,
                            pointHoverRadius: 6,
                            tension: 0.15,
                            spanGaps: true,
                            hidden: true
                        }}
                    ]
                }},
                options: {{
                    responsive: true,
                    maintainAspectRatio: false,
                    interaction: {{
                        mode: 'index',
                        intersect: false
                    }},
                    plugins: {{
                        legend: {{
                            labels: {{
                                color: '#e2e8f0',
                                font: {{ size: 13, weight: '500' }},
                                padding: 18
                            }}
                        }},
                        tooltip: {{
                            backgroundColor: '#0f172a',
                            titleColor: '#38bdf8',
                            bodyColor: '#f8fafc',
                            borderColor: '#334155',
                            borderWidth: 1,
                            padding: 12
                        }}
                    }},
                    scales: {{
                        x: {{
                            ticks: {{
                                color: '#94a3b8',
                                maxTicksLimit: 12,
                                callback: function(val, index) {{
                                    return labels[index] ? labels[index].split(" ")[0] : "";
                                }}
                            }},
                            grid: {{ color: 'rgba(148, 163, 184, 0.1)' }}
                        }},
                        y: {{
                            title: {{
                                display: true,
                                text: 'Taux en Dinar Libyen (LYD)',
                                color: '#94a3b8',
                                font: {{ size: 12 }}
                            }},
                            ticks: {{ color: '#94a3b8' }},
                            grid: {{ color: 'rgba(148, 163, 184, 0.1)' }}
                        }}
                    }}
                }}
            }});
        }}

        function applyFilter(fromDateStr, toDateStr) {{
            const filtered = RAW_DATA.filter(item => {{
                return item.date >= fromDateStr && item.date <= toDateStr;
            }});

            document.getElementById("period-display").innerText = 
                `Période sélectionnée : du ${{fromDateStr}} au ${{toDateStr}} (${{filtered.length}} publications)`;

            renderChart(filtered);
        }}

        // Boutons prédéfinis
        document.querySelectorAll('.btn-preset').forEach(btn => {{
            btn.addEventListener('click', () => {{
                document.querySelectorAll('.btn-preset').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');

                const days = btn.getAttribute('data-days');
                if (days === 'all') {{
                    document.getElementById('date-from').value = minOverallDate;
                    document.getElementById('date-to').value = maxOverallDate;
                    applyFilter(minOverallDate, maxOverallDate);
                    return;
                }}

                const latestDt = new Date(RAW_DATA[RAW_DATA.length - 1].date);
                const fromDt = new Date(latestDt);
                fromDt.setDate(fromDt.getDate() - parseInt(days));

                const fromStr = fromDt.toISOString().split('T')[0];
                const toStr = RAW_DATA[RAW_DATA.length - 1].date;

                document.getElementById('date-from').value = fromStr < minOverallDate ? minOverallDate : fromStr;
                document.getElementById('date-to').value = toStr;

                applyFilter(document.getElementById('date-from').value, toStr);
            }});
        }});

        // Bouton Appliquer les dates personnalisées
        document.getElementById('btn-apply').addEventListener('click', () => {{
            document.querySelectorAll('.btn-preset').forEach(b => b.classList.remove('active'));
            const fromStr = document.getElementById('date-from').value;
            const toStr = document.getElementById('date-to').value;
            if (fromStr && toStr) {{
                applyFilter(fromStr, toStr);
            }}
        }});

        // Bouton Réinitialiser
        document.getElementById('btn-reset').addEventListener('click', () => {{
            document.querySelectorAll('.btn-preset').forEach(b => b.classList.remove('active'));
            const allBtn = document.querySelector('.btn-preset[data-days="all"]');
            if (allBtn) allBtn.classList.add('active');

            document.getElementById('date-from').value = minOverallDate;
            document.getElementById('date-to').value = maxOverallDate;
            applyFilter(minOverallDate, maxOverallDate);
        }});

        // Initialisation par défaut : Période de 1 Mois et Dollar Cash sélectionné
        const latestDtInit = new Date(RAW_DATA[RAW_DATA.length - 1].date);
        const fromDtInit = new Date(latestDtInit);
        fromDtInit.setDate(fromDtInit.getDate() - 30);
        const defaultFromStr = fromDtInit.toISOString().split('T')[0];
        const defaultToStr = RAW_DATA[RAW_DATA.length - 1].date;

        const initialFrom = defaultFromStr < minOverallDate ? minOverallDate : defaultFromStr;
        document.getElementById('date-from').value = initialFrom;
        document.getElementById('date-to').value = defaultToStr;

        applyFilter(initialFrom, defaultToStr);
    </script>
</body>
</html>
"""

    html_path = OUTPUT_DIR / "evolution_cours.html"
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"✅ Graphique interactif avec filtre généré : {html_path}")

def generate_matplotlib_plot(data):
    """Génère le graphique PNG avec matplotlib si disponible."""
    try:
        import matplotlib.pyplot as plt
        import matplotlib.dates as mdates
    except ImportError:
        return

    dates = [datetime.strptime(d["datetime"], "%Y-%m-%d %H:%M:%S") for d in data]
    cash = [d["usd_cash"] for d in data]
    cheque = [d["usd_cheque"] for d in data]
    turkey = [d["turkey_transfer"] for d in data]

    plt.figure(figsize=(14, 7), dpi=120)
    plt.plot(dates, cheque, label="Dollar Chèque (صك)", color="#0284c7", linewidth=2)
    plt.plot(dates, cash, label="Dollar Cash (كاش)", color="#16a34a", linewidth=2)
    plt.plot(dates, turkey, label="Virement Turquie (تركيا)", color="#ea580c", linewidth=1.5, linestyle="--")

    plt.title("Évolution des cours du Dollar - Suq Al-Mushir (Tripoli)", fontsize=14, fontweight="bold")
    plt.xlabel("Date", fontsize=11)
    plt.ylabel("Cours (LYD)", fontsize=11)
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.legend(fontsize=11)

    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m-%d"))
    plt.gca().xaxis.set_major_locator(mdates.AutoDateLocator())
    plt.gcf().autofmt_xdate()

    png_path = OUTPUT_DIR / "evolution_cours.png"
    plt.tight_layout()
    plt.savefig(png_path)
    print(f"✅ Image PNG générée : {png_path}")

if __name__ == "__main__":
    records = load_data()
    print(f"Chargement de {len(records)} points de données.")
    generate_interactive_html(records)
    generate_matplotlib_plot(records)
