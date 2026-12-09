from __future__ import annotations

import os
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT_DIR = Path(__file__).resolve().parents[1]
TIMEZONE_NAME = os.getenv("IRAN_TIMEZONE", "Asia/Tehran")
IRAN_TIMEZONE = ZoneInfo(TIMEZONE_NAME)
API_BASE_URL = "https://v3.football.api-sports.io"
API_TIMEOUT_SECONDS = 30

# The daily fixtures poster keeps the 24-hour window used by the previous
# project: 09:00 in Tehran until 09:00 the following day.
FIXTURES_WINDOW_START_HOUR = 9
FIXTURES_WINDOW_HOURS = 24

OUTPUT_DIR = ROOT_DIR / "output"
CACHE_DIR = ROOT_DIR / ".cache"
LOGO_CACHE_DIR = CACHE_DIR / "team-logos"
FONT_DIR = ROOT_DIR / "assets"

MAX_MATCHES_PER_PAGE = 12
POSTER_WIDTH = 1080

# Match a competition by its provider-supplied name and, where needed, country.
# These are names rather than FotMob IDs: provider IDs must never be reused here.
COMPETITION_RULES = [
    {"names": ["Premier League"], "countries": ["England"]},
    {"names": ["FA Cup"], "countries": ["England"]},
    {"names": ["League Cup", "EFL Cup"], "countries": ["England"]},
    {"names": ["Community Shield"], "countries": ["England"]},
    {"names": ["La Liga", "Primera Division"], "countries": ["Spain"]},
    {"names": ["Copa del Rey"], "countries": ["Spain"]},
    {"names": ["Super Cup"], "countries": ["Spain", "Italy", "Germany"]},
    {"names": ["Serie A"], "countries": ["Italy"]},
    {"names": ["Coppa Italia"], "countries": ["Italy"]},
    {"names": ["Bundesliga"], "countries": ["Germany"]},
    {"names": ["DFB Pokal", "DFB-Pokal"], "countries": ["Germany"]},
    {"names": ["Ligue 1"], "countries": ["France"]},
    {"names": ["Coupe de France"], "countries": ["France"]},
    {"names": ["Trophee des Champions", "Trophée des Champions"], "countries": ["France"]},
    {"names": ["UEFA Champions League"], "countries": ["World"]},
    {"names": ["UEFA Europa League"], "countries": ["World"]},
    {"names": ["UEFA Europa Conference League", "UEFA Conference League"], "countries": ["World"]},
    {"names": ["UEFA Super Cup"], "countries": ["World"]},
    {"names": ["UEFA Nations League"], "countries": ["World"]},
    {"names": ["World Cup", "FIFA World Cup"], "countries": ["World"]},
    {"prefixes": ["World Cup - Qualification", "World Cup Qualification", "World Cup Qualifiers", "FIFA World Cup - Qualification"], "countries": ["World"]},
    {"names": ["European Championship", "Euro"], "countries": ["World"]},
    {"names": ["Copa America", "Copa América"], "countries": ["World"]},
    {"names": ["AFC Asian Cup"], "countries": ["World"]},
    {"names": ["Africa Cup of Nations", "AFCON"], "countries": ["World"]},
    {"names": ["Gold Cup"], "countries": ["World"]},
    {"names": ["AFC Champions League Elite", "AFC Champions League"], "countries": ["World"]},
    {"names": ["AFC Champions League Two"], "countries": ["World"]},
    {"names": ["CONCACAF Champions Cup"], "countries": ["World"]},
    {"names": ["CAF Champions League"], "countries": ["World"]},
    {"names": ["Copa Libertadores", "CONMEBOL Libertadores"], "countries": ["World"]},
    {"names": ["FIFA Club World Cup", "Club World Cup"], "countries": ["World"]},
    {"names": ["FIFA Intercontinental Cup", "Intercontinental Cup"], "countries": ["World"]},
]

# Priority teams retained from the BNJ configuration. Aliases cover common
# provider naming variants; matching is done after accent/punctuation cleanup.
PRIORITY_TEAM_ALIASES = {
    "Liverpool": ["Liverpool", "Liverpool FC"],
    "Arsenal": ["Arsenal", "Arsenal FC"],
    "Manchester City": ["Manchester City", "Man City", "Manchester City FC"],
    "Manchester United": ["Manchester United", "Man United", "Man Utd", "Manchester United FC"],
    "Chelsea": ["Chelsea", "Chelsea FC"],
    "Tottenham": ["Tottenham", "Tottenham Hotspur", "Tottenham Hotspur FC"],
    "Juventus": ["Juventus", "Juventus FC"],
    "AC Milan": ["AC Milan", "Milan"],
    "Inter": ["Inter", "Inter Milan", "FC Internazionale Milano"],
    "Bayern Munich": ["Bayern Munich", "FC Bayern München", "Bayern Munchen"],
    "Borussia Dortmund": ["Borussia Dortmund", "Dortmund"],
    "Paris Saint-Germain": ["Paris Saint-Germain", "Paris Saint Germain", "PSG"],
    "Real Madrid": ["Real Madrid", "Real Madrid CF"],
    "Barcelona": ["Barcelona", "FC Barcelona"],
    "Atletico Madrid": ["Atletico Madrid", "Atlético Madrid", "Atletico de Madrid"],
}

PERSIAN_LEAGUE_NAMES = {
    "Premier League": "لیگ برتر انگلیس",
    "FA Cup": "جام حذفی انگلیس",
    "League Cup": "جام اتحادیه انگلیس",
    "EFL Cup": "جام اتحادیه انگلیس",
    "Community Shield": "سوپرجام انگلیس",
    "La Liga": "لالیگا",
    "Primera Division": "لالیگا",
    "Copa del Rey": "جام حذفی اسپانیا",
    "Serie A": "سری آ ایتالیا",
    "Coppa Italia": "جام حذفی ایتالیا",
    "Bundesliga": "بوندسلیگا",
    "DFB Pokal": "جام حذفی آلمان",
    "DFB-Pokal": "جام حذفی آلمان",
    "Ligue 1": "لیگ یک فرانسه",
    "Coupe de France": "جام حذفی فرانسه",
    "UEFA Champions League": "لیگ قهرمانان اروپا",
    "UEFA Europa League": "لیگ اروپا",
    "UEFA Europa Conference League": "لیگ کنفرانس اروپا",
    "UEFA Conference League": "لیگ کنفرانس اروپا",
    "UEFA Super Cup": "سوپرجام اروپا",
    "UEFA Nations League": "لیگ ملت‌های اروپا",
    "World Cup": "جام جهانی",
    "FIFA World Cup": "جام جهانی",
    "European Championship": "جام ملت‌های اروپا",
    "Copa America": "کوپا آمریکا",
    "Copa América": "کوپا آمریکا",
    "AFC Asian Cup": "جام ملت‌های آسیا",
    "Africa Cup of Nations": "جام ملت‌های آفریقا",
    "Gold Cup": "جام طلایی کونکاکاف",
    "AFC Champions League Elite": "لیگ قهرمانان آسیا الیت",
    "AFC Champions League Two": "لیگ قهرمانان آسیا ۲",
    "CONCACAF Champions Cup": "جام قهرمانان کونکاکاف",
    "CAF Champions League": "لیگ قهرمانان آفریقا",
    "Copa Libertadores": "کوپا لیبرتادورس",
    "CONMEBOL Libertadores": "کوپا لیبرتادورس",
    "World Cup - Qualification Europe": "انتخابی جام جهانی اروپا",
    "World Cup - Qualification South America": "انتخابی جام جهانی آمریکای جنوبی",
    "World Cup - Qualification Asia": "انتخابی جام جهانی آسیا",
    "Super Cup": "سوپرجام",
    "FIFA Club World Cup": "جام جهانی باشگاه‌ها",
    "FIFA Intercontinental Cup": "جام بین‌قاره‌ای فیفا",
}

FINAL_STATUSES = {"FT", "AET", "PEN", "AWD", "WO"}
FIXTURE_EXCLUDED_STATUSES = {"CANC", "ABD"}
