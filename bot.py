import requests
import numpy as np
from scipy.stats import poisson
import schedule
import time
from datetime import datetime

class FootballOddsBot:
    def __init__(self):
        self.api_key = "E08075a99ae25b334cd97b274ed2a729"
        self.telegram_token = "8492928572:AAFf_gNkUxTQSjeMN_EhMI40VnvPKPfSrOo"
        self.chat_id = "8066634898"
        self.base_url = "https://v3.football.api-sports.io"
        self.headers = {'x-rapidapi-key': self.api_key, 'x-rapidapi-host': 'v3.football.api-sports.io'}
        
        self.leagues = [
            {'name': '🏴󠁧󠁢󠁥󠁮󠁧󠁿 الدوري الإنجليزي', 'id': 39},
            {'name': '🇪🇸 الدوري الإسباني', 'id': 140},
            {'name': '🇮🇹 الدوري الإيطالي', 'id': 135},
            {'name': '🇩🇪 الدوري الألماني', 'id': 78},
            {'name': '🇫🇷 الدوري الفرنسي', 'id': 61},
            {'name': '🇧🇷 الدوري البرازيلي', 'id': 71},
            {'name': '🇦🇷 الدوري الأرجنتيني', 'id': 128}
        ]

    def send_telegram(self, message):
        url = f"https://api.telegram.org/bot{self.telegram_token}/sendMessage"
        requests.post(url, data={"chat_id": self.chat_id, "text": message, "parse_mode": "Markdown"})

    def get_avg_goals(self, team_id, league_id):
        params = {'league': league_id, 'season': 2026, 'team': team_id}
        try:
            res = requests.get(f"{self.base_url}/teams/statistics", headers=self.headers, params=params).json()
            return float(res['response']['goals']['for']['average']['total'])
        except:
            return 1.35

    def calculate_market_odds(self, avg_h, avg_a):
        # حساب احتمالات تسجيل أهداف محددة (0, 1, 2)
        p0 = poisson.pmf(0, avg_h) * poisson.pmf(0, avg_a) # احتمال 0-0
        p1 = (poisson.pmf(1, avg_h) * poisson.pmf(0, avg_a)) + (poisson.pmf(0, avg_h) * poisson.pmf(1, avg_a)) # احتمال هدف واحد فقط
        p2 = (poisson.pmf(2, avg_h) * poisson.pmf(0, avg_a)) + (poisson.pmf(0, avg_h) * poisson.pmf(2, avg_a)) + (poisson.pmf(1, avg_h) * poisson.pmf(1, avg_a)) # احتمال هدفين فقط

        # حساب الاحتمالات المئوية
        prob_over_05 = (1 - p0) * 100
        prob_over_15 = (1 - (p0 + p1)) * 100
        prob_over_25 = (1 - (p0 + p1 + p2)) * 100

        # حساب الـ Odds (تجنب القسمة على صفر)
        odd_05 = 100 / prob_over_05 if prob_over_05 > 0 else 0
        odd_15 = 100 / prob_over_15 if prob_over_15 > 0 else 0
        odd_25 = 100 / prob_over_25 if prob_over_25 > 0 else 0

        return {
            '0.5': (prob_over_05, odd_05),
            '1.5': (prob_over_15, odd_15),
            '2.5': (prob_over_25, odd_25)
        }

    def run_daily_report(self):
        today = datetime.now().strftime('%Y-%m-%d')
        self.send_telegram(f"📊 *تقرير التوقعات والـ Odds ليوم: {today}*")

        for league in self.leagues:
            params = {'league': league['id'], 'date': today}
            fixtures = requests.get(f"{self.base_url}/fixtures", headers=self.headers, params=params).json().get('response', [])

            if not fixtures: continue

            msg = f"🏆 *{league['name']}*\n"
            for fix in fixtures:
                h_id, a_id = fix['teams']['home']['id'], fix['teams']['away']['id']
                h_name, a_name = fix['teams']['home']['name'], fix['teams']['away']['name']

                avg_h = self.get_avg_goals(h_id, league['id'])
                avg_a = self.get_avg_goals(a_id, league['id'])
                
                res = self.calculate_market_odds(avg_h, avg_a)

                msg += f"⚽ `{h_name} vs {a_name}`\n"
                msg += f"🔸 +0.5: *%{res['0.5'][0]:.0f}* (Odd: `{res['0.5'][1]:.2f}`)\n"
                msg += f"🔸 +1.5: *%{res['1.5'][0]:.0f}* (Odd: `{res['1.5'][1]:.2f}`)\n"
                msg += f"🔸 +2.5: *%{res['2.5'][0]:.0f}* (Odd: `{res['2.5'][1]:.2f}`)\n"
                msg += "───\n"
                time.sleep(1.2)

            self.send_telegram(msg)

bot = FootballOddsBot()
schedule.every().day.at("00:00").do(bot.run_daily_report)

while True:
    schedule.run_pending()
    time.sleep(30)
