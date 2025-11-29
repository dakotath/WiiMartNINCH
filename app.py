# Nintendo USA Youtube API: https://www.googleapis.com/youtube/v3/search?key=AIzaSyAzTlzJ_YjwEWjxKXLcwOJVwiCgHVo0s5A&channelId=UCGIY_O-8vW4rfX98KlMkvRg&part=snippet,id&order=date&maxResults=10&type=video
# port 8072 for ninch
from flask import Flask, request, Response, send_file
import random
from ninch_db import NinchDB
import requests
import json

# Load config
config = {}
with open("siteconfig.json", "r") as sConfig:
    config = json.loads(sConfig.read())

db = NinchDB(host=config["dbHost"], user=config["dbUser"], password=config["dbPass"], database=config["dbName"])

# Database Dict Helpers
# CheckChanges2UserRegANDLang
DB_STATUS_REGION_CHANGE = 0
DB_STATUS_LANGUAGE_CHANGE = 1

# Return Codes
NINCH_ERROR_SUCCESS = 200
NINCH_ERROR_REGCHNG = 108

# Change region and language
def ChangeRegANDLang(serial, reg, lang):
    if db.CheckUserExists(serial):
        user = db.GetUser(serial)
        curReg = user["region"]
        curLang = user["language"]
        
        # Logger
        if curReg != reg:
            db.AppendActivity(serial, {
                "type": "ChangedRegion",
            })
        if curLang != lang:
            db.AppendActivity(serial, {
                "type": "ChangedLanguage",
            })

        db.ChangeRegion(serial, reg)
        db.ChangeLanguage(serial, lang)

# DB Data Keep-Intacter
def CheckChanges2UserRegANDLang(serial, reg, lang):
    if db.CheckUserExists(serial):
        userData = db.GetUser(serial)
        userReg = userData["region"]
        userLang = userData["language"]
        changeStat = [False, False]
        if reg != userReg:
            changeStat[DB_STATUS_REGION_CHANGE] = True
        if lang != userLang:
            changeStat[DB_STATUS_LANGUAGE_CHANGE] = True

        # AutoChange
        if changeStat[DB_STATUS_REGION_CHANGE] or changeStat[DB_STATUS_LANGUAGE_CHANGE]:
            ChangeRegANDLang(serial, reg, lang)
        return changeStat
    return None

# Create app
app = Flask(__name__)

# Default route
@app.route("/")
def mainRoute():
    print(f"Accessed by IP: {request.headers['X-Real-IP']}")
    return {"code": 200, "msg": "You've accessed NINCH server.", "ip": f"{request.headers['X-Real-IP']}"}

# Configuration Route
@app.route("/<int:ninchVersion>/cgi-bin/config.cgi", methods=['GET', 'POST'])
def configureRoute(ninchVersion):
    print(f"Accessed by IP: {request.headers['X-Real-IP']}")
    if request.method == 'GET':
        resp = Response("Invalid method: GET", status=405)
        resp.headers["x-result"] = "1"   # or whatever error code you want
        return resp
    elif request.method == 'POST':
        # Get user info
        userSerial = request.form.get("serialNumber").split(' ')[0]
        platform = request.form.get("platform")
        countryCode = request.form.get("platform")

        # Check user exists
        if db.CheckUserExists(userSerial) == False:
            db.AddUser(userSerial)
        
        # Print Info
        print(request.data)
        print(request.form)

        # Extract the binary string from the POST data
        bindata = request.form.get("bindata")

        if bindata is None:
            return Response("Missing bindata field", status=400)

        # Convert Python string → raw bytes (0–255 preserved)
        raw_bytes = bindata.encode("utf-8")

        # Write to a binary file
        with open("output.bin", "wb") as f:
            f.write(raw_bytes)
        
        # Response
        resp = Response("OK", status=655)
        resp.headers["X-FJHIEK"] = "0"
        resp.headers["X-RESULT"] = "0"
        return resp        

# CSData Provider
@app.route("/<int:ninchVersion>/<string:region>/<string:lang>/csdata.LZ")
def CSDataRoute(ninchVersion, region, lang):
    print(f"Accessed by IP: {request.headers['X-Real-IP']}")
    print(f"Got request from an {lang} {region} Wii running NINCHv{ninchVersion}")
    print("User-Agent:", request.headers.get("User-Agent"))

    # Return csdata
    return send_file(f"v6/{region}/{lang}_csdata.LZ")

# DLList Provider
@app.route("/f/248/49125/1h/entus.wapp.wii.com/<int:ninchVersion>/<string:relID>/list/<string:region>/<string:lang>/<string:dllist>.LZ")
def DLListRoute(ninchVersion, relID, region, lang, dllist):
    print(f"Accessed by IP: {request.headers['X-Real-IP']}")
    serial = request.headers.get("User-Agent").split(' ')[0] ; changes = CheckChanges2UserRegANDLang(serial, region, lang)
    resCode = NINCH_ERROR_SUCCESS
    if changes != None:
        if changes[DB_STATUS_REGION_CHANGE] or changes[DB_STATUS_LANGUAGE_CHANGE]:
            resCode = NINCH_ERROR_REGCHNG
    return send_file("testing.LZ"), resCode

# Thumbnail Provider
@app.route("/f/248/49125/1h/entus.wapp.wii.com/<int:ninchVersion>/<string:relID>/thumbnail/<string:region>/<string:lang>/<string:dllist>-<string:thumbnailBase>.thumb")
def ThumbnailRoute(ninchVersion, relID, region, lang, dllist, thumbnailBase):
    # Terminal Log
    print(f"Accessed by IP: {request.headers['X-Real-IP']}")
    print(f"An {region} {lang} Wii (NINCHv{ninchVersion}): Accessing thumbnail base {thumbnailBase} for DLList {dllist}")
    return send_file("testing.thumb")

# Video Provider
@app.route("/f/248/<int:unknown1>/1h/<string:url>.wapp.wii.com/<int:ninchVersion>/<string:relID>/movie/<string:region>/<string:lang>/<string:movieID>-<string:movieQuality>")
def VideoRoute(unknown1, url, ninchVersion, relID, region, lang, movieID, movieQuality):
    print(f"Accessed by IP: {request.headers['X-Real-IP']}")
    print(f"An {region} {lang} Wii (NINCHv{ninchVersion}): Accessing movie {movieID} at quality level {movieQuality}")
    return {"yes": "yes"}

@app.route("/f/248/<int:unknown1>/1h/<string:url>.wapp.wii.com/<int:ninchVersion>/<string:relID>/movie/<string:region>/<string:lang>/<int:movieID>-<string:movieQuality>.mo")
def VideoRoute2(unknown1, url, ninchVersion, relID, region, lang, movieID, movieQuality):
    print(f"Accessed by IP: {request.headers['X-Real-IP']}")
    print(f"An {region} {lang} Wii (NINCHv{ninchVersion}): Sending movie {movieID} at quality level {movieQuality}")
    videos = db.GetAllVideos()
    return send_file(f"mobiclip/{videos[movieID-1]['videoFile']}")

@app.route("/f/248/<int:unknown1>/1h/<string:url>.wapp.wii.com/<int:ninchVersion>/<string:relID>/system/<string:region>/<string:lang>/<string:movieID>-<string:movieQuality>.mo")
def TestVideoRoute(unknown1, url, ninchVersion, relID, region, lang, movieID, movieQuality):
    print(f"Accessed by IP: {request.headers['X-Real-IP']}")
    print(f"An {region} {lang} Wii (NINCHv{ninchVersion}): Sending movie {movieID} at quality level {movieQuality}")
    return send_file("mobiclip/sample_fixed.mo")

# System DS
@app.route("/f/248/<int:unknown1>/1h/<string:url>.wapp.wii.com/<int:ninchVersion>/<string:relID>/system/<string:region>/<string:lang>/<int:fID>.bin")
def dsSystem(unknown1, url, ninchVersion, relID, region, lang, fID):
    print(f"Accessed by IP: {request.headers['X-Real-IP']}")
    print(f"An {region} {lang} Wii (NINCHv{ninchVersion}): Accessing DS Game Rec Info")
    return send_file(f"system/{fID}.bin")

# DS Trials
@app.route("/f/248/<int:unknown1>/1h/<string:url>.wapp.wii.com/<int:ninchVersion>/<string:relID>/dstrial/<string:region>/<string:lang>/<int:id>.bin")
def dsTrial(unknown1, url, ninchVersion, relID, region, lang, id):
    # TODO: Implement more DS trials
    return send_file(f"trials/{id}.nds-output.bin")

# Software Info
@app.route("/f/248/<int:unknown1>/1h/<string:url>.wapp.wii.com/<int:ninchVersion>/<string:relID>/soft/<string:region>/<string:lang>/<string:infoID>.info")
def softwareInfo(unknown1, url, ninchVersion, relID, region, lang, infoID):
    print(f"Accessed by IP: {request.headers['X-Real-IP']}")
    print(f"An {region} {lang} Wii (NINCHv{ninchVersion}) is accessing software info {infoID}")
    return send_file(f"soft/US/en/{infoID}.info")

@app.route("/<int:ninchVersion>/cgi-bin/bookmark.cgi", methods=['GET', 'POST'])
def softwareBookmark(ninchVersion):
    print(f"Accessed by IP: {request.headers['X-Real-IP']}")
    print(f"A Wii (NINCHv{ninchVersion}) is posting a fav")
    print(request.form)
    print(request.data)
    return "", 404

# Channel Recommendations
@app.route("/<int:ninchVersion>/cgi-bin/review.cgi", methods=['GET', 'POST'])
def channelRecommendation(ninchVersion):
    print(f"Accessed by IP: {request.headers['X-Real-IP']}")
    if request.method == "POST":
        # Handle POST
        print(f"A user with NINCHv{ninchVersion} is posting a channel review")
        print("User-Agent:", request.headers.get("User-Agent"))
        print(request.data)
        print(request.form)
        
        # Recommendation 2 Data
        recData = {
            "version": request.form.get("version"),
            "platform": request.form.get("platform"),
            "countryCode": int(request.form.get("countryCode")),
            "initialCode": request.form.get("initialcode"),
            "serialNo": request.form.get("serialNumber").split(' ')[0],
            "playtime": request.form.get("playtime"),
            "version": request.form.get("version"),
            
            # Questions
            "gender": "Male" if request.form.get("q1") == "1" else "Female",
            "age": int(request.form.get("q2")),
            "rating": int(request.form.get("q3")),
            "appeal": "Everyone" if request.form.get("q4") == "0" else "Gamers",
            "mood": "Casual" if request.form.get("q5") == "0" else "Hardcore",
            "bestPlayedWhen": "With Friends" if request.form.get("q6") == "1" else "Alone",
            "unknown_q7": request.form.get("q7"),
        }

        # Add data to database
        db.AppendRecommendation(recData)

        resp = Response("OK", status=200)
        resp.headers["x-result"] = "0"
        return resp
    elif request.method == "GET":
        resp = Response("Invalid method: GET", status=405)
        resp.headers["x-result"] = "1"
        return resp

# Obtain Channel Recommendations
@app.route("/<int:ninchVersion>/cgi-bin/getreview.cgi", methods=['GET', 'POST'])
def obtainChannelRecommendation(ninchVersion):
    print(f"Accessed by IP: {request.headers['X-Real-IP']}")
    if request.method == 'GET':
        serial = request.args.get("serial")
        recommendations = db.GetRecommendations(serial)
        return recommendations
    elif request.method == 'POST':
        serial = request.headers.get("User-Agent").split(' ')[0]

        # Get reviews
        records = db.GetRecommendations(serial)

        # Start response (Length of records)
        response_text = f"{len(records)}\n"

        # Add record lines
        for rec in records:
            titleID = rec["titleID"]
            platform = rec["platform"]
            qBase = {
                "q1": "0" if rec["gender"] == "male" else "1",
                "q2": str(rec["age"]),   # stays numeric, but form uses string
                "q3": str(rec["ratingPercent"]),  # 0–100 rating
                "q4": "0" if rec["appeal"] == "Everyone" else "1",
                "q5": "0" if rec["mood"] == "Casual" else "1",
                "q6": "0" if rec["bestPlayedWhen"] == "With Friends" else "1",
                "q7": "0" if str(rec["q7"]) == "nil" else "1"
            }

            # Form response line
            response_text += f"{titleID},{platform},0,{qBase['q1']},{qBase['q2']},{qBase['q3']},{qBase['q4']},{qBase['q5']},{qBase['q6']},{qBase['q7']}\n"
        
        # Delete last \n from string to properly finish formatting
        response_text = response_text[:-1]
        print(response_text)

        # Send response
        resp = Response(response_text, mimetype="text/html")
        resp.headers["X-FJHIEK"] = "0"
        resp.headers["X-RESULT"] = "0"

        return resp

# Delete Channel Recommendations
@app.route("/<int:ninchVersion>/cgi-bin/delreview.cgi", methods=['GET', 'POST'])
def deleteChannelRecommendation(ninchVersion):
    print(f"Accessed by IP: {request.headers['X-Real-IP']}")
    # Delete all recomendations
    serial = request.headers.get("User-Agent").split(' ')[0]
    db.DeleteRecommendations(serial)

    # Form a response
    resp = Response("", mimetype="text/html")
    resp.headers["X-FJHIEK"] = "0"
    resp.headers["X-RESULT"] = "0"

    return resp

# Accoplishment
@app.route("/<int:ninchVersion>/cgi-bin/accomplishment.cgi", methods=['GET', 'POST'])
def AccomplishmentRoute(ninchVersion):
    print(f"Accessed by IP: {request.headers['X-Real-IP']}")
    if request.method == "POST":
        # Handle POST
        print(f"A user with NINCHv{ninchVersion} is posting an accomplishment")
        print("User-Agent:", request.headers.get("User-Agent"))
        print(request.data)
        print(request.form)
        resp = Response("OK", status=200)
        resp.headers["x-result"] = "0"
        return resp
    elif request.method == "GET":
        resp = Response("Invalid method: GET", status=405)
        resp.headers["x-result"] = "1"
        return resp


# Start server
if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=8072,
        debug=False
    )