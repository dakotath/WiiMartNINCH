import json
from ninch_db import NinchDB

# Load config
appConfig = {}
with open("siteconfig.json", "r") as sConfig:
    appConfig = json.loads(sConfig.read())

db = NinchDB(appConfig["dbHost"], appConfig["dbUser"], appConfig["dbPass"], appConfig["dbName"])

db.AddDemo("0.nds", "Rythm Heaven Demo", "Play with beats")