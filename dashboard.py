# dashboard.py
# (C)2025 Dakota Thorpe, All Rights Reserved
# This script is written exclusivly for use on WiiMart
# Main dashboard for Nintendo Channel

import os
import html
import json
import hashlib
import random
import subprocess
import flask_login
from flask_login import current_user
from ninch_db import NinchDB
from datetime import datetime
from popularTitleFetcher import RecommendationsAPI
from flask import Flask, render_template, request, redirect, send_file
from werkzeug.utils import secure_filename

# Folders
DSROM_UPLOAD_FOLDER = 'trials'
VIDEO_UPLOAD_FOLDER = 'mobiclip'
DSROM_ALLOWED_EXTENSIONS = {'nds', 'nintendods'}
VIDEO_ALLOWED_EXTENSIONS = {'mo', 'mclip', 'mobiclip'}

# Python command
PYTHON_COMMAND = "python3"

# Flask app
login_mgr = flask_login.LoginManager()
app = Flask(__name__)
app.secret_key = random.randbytes(32).hex()

# Setup login manager
login_mgr.init_app(app)

# Load config
appConfig = {}
with open("siteconfig.json", "r") as sConfig:
    appConfig = json.loads(sConfig.read())

# Ninch DB
db = NinchDB(appConfig["dbHost"], appConfig["dbUser"], appConfig["dbPass"], appConfig["dbName"])
rAPI = RecommendationsAPI()

# Check allowed file
def allowed_file(filename, type):
    if type == "DSFiles":
        return '.' in filename and filename.rsplit('.', 1)[1].lower() in DSROM_ALLOWED_EXTENSIONS
    elif type == "MovieFiles":
        return '.' in filename and filename.rsplit('.', 1)[1].lower() in VIDEO_ALLOWED_EXTENSIONS

# Required by flask-login
class User(flask_login.UserMixin):
    def __init__(self, user_id, email, accessLevel, sitePerferedTheme,
                 hasAdminTools,
                 canManageUsers,
                 canManageVideos,
                 canViewStats,
                 canManageRecommendations,
                 canManageDSDemos,
                 canUploadVideos):
        
        # Set user base
        self.id = user_id
        self.email = email
        self.accessLevel = accessLevel
        self.loginTime = None
        self.sitePerferedTheme = sitePerferedTheme

        # Access levels
        self.hasAdminTools = hasAdminTools
        self.canManageUsers = canManageUsers
        self.canManageVideos = canManageVideos
        self.canViewStats = canViewStats
        self.canManageRecommendations = canManageRecommendations
        self.canManageDSDemos = canManageDSDemos
        self.canUploadVideos = canUploadVideos

    def setLoginTime(self, time):
        self.loginTime = time

# Session Restoration
@login_mgr.user_loader
def user_loader(user_id):
    sql = "SELECT id, email, accessLevel, sitePerferedTheme, hasAdminTools, canManageUsers, canManageVideos, canViewStats, canManageRecommendations, canManageDSDemos, canUploadVideos FROM site_users WHERE id = %s"
    result = db.query(sql, (user_id,))

    if not result:
        return None

    u = result[0]
    return User(u["id"], u["email"], u["accessLevel"], u["sitePerferedTheme"],
                u["hasAdminTools"],
                u["canManageUsers"],
                u["canManageVideos"],
                u["canViewStats"],
                u["canManageRecommendations"],
                u["canManageDSDemos"],
                u["canUploadVideos"])


# Login request loader
@login_mgr.request_loader
def request_loader(request):
    email = request.form.get("email")
    password = request.form.get("password")

    if not email or not password:
        return None

    # Fetch user by email
    sql = "SELECT id, email, password, accessLevel, sitePerferedTheme, hasAdminTools, canManageUsers, canManageVideos, canViewStats, canManageRecommendations, canManageDSDemos, canUploadVideos FROM site_users WHERE email = %s"
    result = db.query(sql, (email,))

    if not result:
        return None

    row = result[0]

    # Hash and verify password
    hashed = hashlib.sha256(password.encode("utf-8")).hexdigest()
    if hashed != row["password"]:
        return None
    
    return User(row["id"], row["email"], row["accessLevel"], row["sitePerferedTheme"],
                row["hasAdminTools"],
                row["canManageUsers"],
                row["canManageVideos"],
                row["canViewStats"],
                row["canManageRecommendations"],
                row["canManageDSDemos"],
                row["canUploadVideos"])


# 401 Handler
@login_mgr.unauthorized_handler
def unauthorized_handler():
    return render_template("login.html", message="Please Login First", appConfig=appConfig, user=current_user), 401

# Logout handler
@app.route('/logout')
def logout():
    flask_login.logout_user()
    return render_template("login.html", message="Sucessfully logged out", appConfig=appConfig), 401

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = html.escape(request.form["email"])
        password = html.escape(request.form["password"])

        sql = "SELECT id, email, accessLevel, sitePerferedTheme, hasAdminTools, canManageUsers, canManageVideos, canViewStats, canManageRecommendations, canManageDSDemos, canUploadVideos FROM site_users WHERE email = %s"
        result = db.query(sql, (email,))

        if result:
            row = result[0]
            if db.site_verify_password(email, password):
                user = User(row["id"], row["email"], row["accessLevel"], row["sitePerferedTheme"],
                row["hasAdminTools"],
                row["canManageUsers"],
                row["canManageVideos"],
                row["canViewStats"],
                row["canManageRecommendations"],
                row["canManageDSDemos"],
                row["canUploadVideos"])
                user.setLoginTime(datetime.now())
                flask_login.login_user(user)
                return redirect("/")
        
        return render_template("login.html", error="Invalid credentials", appConfig=appConfig)

    return render_template("login.html", appConfig=appConfig)

# Signup
@app.route("/signup", methods=['GET', 'POST'])
def signupRoute():
    if request.method == "POST":
        # Handle Signup
        email = html.escape(request.form["email"])
        password = html.escape(request.form["password"])

        # Add user
        db.site_add_user(email, password)

        # AutoLogin
        sql = "SELECT id, email, accessLevel, sitePerferedTheme, hasAdminTools, canManageUsers, canManageVideos, canViewStats, canManageRecommendations, canManageDSDemos, canUploadVideos FROM site_users WHERE id = %s"
        result = db.query(sql, (email,))
        if result:
            row = result[0]
            user = User(row["id"], row["email"], row["accessLevel"], row["sitePerferedTheme"],
            row["hasAdminTools"],
            row["canManageUsers"],
            row["canManageVideos"],
            row["canViewStats"],
            row["canManageRecommendations"],
            row["canManageDSDemos"],
            row["canUploadVideos"])
            user.setLoginTime(datetime.now())
            flask_login.login_user(user)
            return redirect("/")
        else:
            return "You recently just added your user, but the database fckin lost it"
    else:
        return render_template("signup.html", appConfig=appConfig)

# User Access Permissions
def getAccessPerms():
    # TODO: Implement serverside seperate settings for this
    siteUser = {
        "accessLevel": current_user.accessLevel,
        "hasAdminTools": True if current_user.hasAdminTools == 1 else False,
        "canManageUsers": True if current_user.canManageUsers == 1 else False,
        "canManageVideos": True if current_user.canManageVideos == 1 else False,
        "canViewStats": True if current_user.canViewStats == 1 else False,
        "canManageRecommendations": True if current_user.canManageRecommendations == 1 else False,
        "canManageDSDemos": True if current_user.canManageDSDemos == 1 else False,
        "canUploadVideos": True if current_user.canUploadVideos == 1 else False,
        "theme": current_user.sitePerferedTheme
    }
    return siteUser

# ----------- Data API -------------------
@app.route("/API/stats")
@flask_login.login_required
def statsAPI():
    # User must be an Admin to do this
    if getAccessPerms()["accessLevel"] == "Admin" and getAccessPerms()["canViewStats"]:
        # Get all status
        titleRecommendations = db.GetAllRecommendations()
        stats = rAPI.calculate_stats(titleRecommendations)
        popTi = rAPI.GetMostUsedTitle()

        # Set return code
        stats["code"] = 200

        # Set other status's
        stats["mostPopTitle"] = popTi
        stats["infoFiles"] = db.GetNumberOfInfoFiles()["fileCount"] ; stats["infoFilesSize"] = db.GetNumberOfInfoFiles()["totalSize"]
        stats["movieFiles"] = db.GetNumberOfMovieFiles()["fileCount"] ; stats["movieFilesSize"] = db.GetNumberOfMovieFiles()["totalSize"]
        stats["mp4Files"] = db.GetNumberOfMP4Files()["fileCount"] ; stats["mp4FilesSize"] = db.GetNumberOfMP4Files()["totalSize"]
        stats["thumbnailFiles"] = db.GetNumberOfThumbnailFiles()["fileCount"] ; stats["thumbnailFilesSize"] = db.GetNumberOfThumbnailFiles()["totalSize"]
        return stats
    else:
        return {"code": 401, "msg": "You do not withold valid permissons to view this API"}, 401

@app.route("/API/videoList")
@flask_login.login_required
def videoListAPI():
    videos = db.GetAllVideos()
    resp = {
        "code": 200,
        "videos": videos
    }
    return resp

@app.route("/API/demoList")
@flask_login.login_required
def demoListAPI():
    demos = db.GetAllDemos()
    resp = {
        "code": 200,
        "demos": demos
    }
    return resp

# Upload Demo
@app.route("/API/uploadDemo", methods=['GET', 'POST'])
@flask_login.login_required
def uploadDemoAPI():
    # Base response
    resp = {
        "code": 1,
        "message": "FliskyAPI Base Response"
    }

    # Check for GET, because hes not valid
    if request.method == 'GET':
        resp = {
            "code": 405,
            "message": "Invalid method for uploading a demo"
        }
    
    # If post, then accept
    elif request.method == 'POST':
        # Get form data
        formData = {
            "title": request.form.get("title"),
            "subtitle": request.form.get("subtitle"),
            "titleID": request.form.get("titleID"),
            "rating_id": request.form.get("rating_id"),
            "isNew": 1 if request.form.get("isNew") == 'on' else 0,
        }

        # Make entry
        db.AddDemo("unset.nds",
                   title=formData["title"],
                   subtitle=formData["subtitle"],
                   ratingID=formData["rating_id"],
                   isNew=formData["isNew"])

        # Get entry ID
        entry = db.GetDemoByTitle(formData["title"])
        entryID = entry["id"]

        # Reset ID
        db.UpdateDemoByID(entryID, ROMFile=f"{entryID}.nds")

        # Save ROM file (trials/romID.nds-output.bin)
        ROMFile = request.files['ROMFile']

        # Check for ROM presence
        if not ROMFile:
            resp["code"] = 500
            resp["message"] = "ROMFile was not contained in the form"
            return resp

        # Check for ROM file
        if ROMFile and ROMFile.filename == '':
            resp["code"] = 500
            resp["message"] = "No ROM file was submitted"
            return resp
        
        # Save ROM
        if allowed_file(ROMFile.filename, "DSFiles"):
            # Ensure integrity of filename to avoid malpractice filenames
            filename = secure_filename(ROMFile.filename)

            # Set save path
            directFName = f"{entryID}.nds"
            savePath = os.path.join(DSROM_UPLOAD_FOLDER, directFName)

            # Save file to path
            ROMFile.save(savePath)

            # Convert to trial
            result = subprocess.run(
                [
                    PYTHON_COMMAND,
                    "Nintendo_Channel/dstrial_header.py",
                    savePath,
                    formData["title"],
                    "AAAA" # Set to all A's for now
                ],
                capture_output=True,
                text=True
            )

            # Delete old ROM file
            os.remove(savePath)

            # Formulate response
            resp["code"] = 200
            resp["message"] = "Succesfully uploaded ROM"
            resp["filename"] = filename
            resp["save_path"] = savePath
    
    # Return response
    return resp

# Update demo
@app.route("/API/updatedemo", methods=['GET', 'POST'])
@flask_login.login_required
def updateDemo():
    # Base response
    resp = {
        "code": 1,
        "message": "FliskyAPI Base Response"
    }

    # Ensure permissions
    if current_user.canManageDSDemos:
        print("TODO: Finish DS updater API")

        # Get data
        data = request.get_json()  # <-- THIS reads your JSON body
        demoID = int(data.get("id"))
        demoTitle = data.get("title")
        demoSubtitle = data.get("subtitle")
        demoRatingID = int(data.get("rating_id"))
        demoIsNew = 1 if data.get("isNew") else 0

        # Get new data
        db.UpdateDemoByID(demoID,
                          title=demoTitle,
                          subtitle=demoSubtitle,
                          rating_id=demoRatingID,
                          isNew=demoIsNew)

        # Set code
        resp["code"] = 200
        resp["message"] = "Updated demo"
    else:
        resp["code"] = 401
        resp["message"] = "You are not authorized to update DS demos"
    
    # Return whatever response was created
    return resp

# Demo Deleter
@app.route("/API/deletedemo", methods=['GET', 'POST'])
@flask_login.login_required
def deleteDemoAPI():
    # Base response
    resp = {
        "code": 1,
        "message": "FliskyAPI Base Response"
    }

    # Ensure permissions
    if current_user.canManageDSDemos:
        # Get rom path
        data = request.get_json()
        demoID = int(data.get("id"))
        DSDemo = db.GetDemoByID(demoID)

        # Path
        os.remove(os.path.join(DSROM_UPLOAD_FOLDER, DSDemo["ROMFile"]) + "-output.bin")
        print(DSDemo["ROMFile"] + " Was deleted")

        # Remove DB entry
        db.DeleteDemoByID(demoID)

        # Set response
        resp["code"] = 200
        resp["message"] = f"{DSDemo['ROMFile']} was deleted from the system and database"
    else:
        resp["code"] = 401
        resp["message"] = "You are not authorized to update DS demos"
    
    # Return response
    return resp

@app.route("/API/regenListNow")
@flask_login.login_required
def regenListNowAPI():
    # Base response
    resp = {
        "code": 1,
        "message": "FliskyAPI Base Response"
    }

    # Ensure perms
    if current_user.hasAdminTools:
        result = subprocess.run(
            [
                PYTHON_COMMAND,
                "nolist_dllist.py",
            ],
            cwd="Nintendo_Channel/",
            check=True,
            capture_output=True,
            text=True
        )
        resp["code"] = 200
        resp["message"] = "Ran Command Sucesfully"
        resp["stdout"] = result.stdout
        resp["stderr"] = result.stderr
    
    # No perms
    else:
        resp["code"] = 401
        resp["message"] = "You do not have admin tools"
    
    # Return response
    return resp

# THIS TENDS TO FAIL AND CRASH
@app.route("/API/getThumbnail", methods=['GET'])
@flask_login.login_required
def getThumbnailFile():
    # Return thumbnail
    videoID = request.args.get('id', type=int)
    videoThumbnail = None
    for vid in db.GetAllVideos():
        if int(vid["id"]) == videoID:
            return send_file(f"dlThumbs/{vid['thumbnailFile']}")
    
    return send_file(f"dlThumbs/unknown.jpg")

# ----------- Overall Data ---------------
@app.route("/")
@flask_login.login_required
def mainRoute():
    # Get title recommendations
    titleRecommendations = db.GetAllRecommendations()
    stats = rAPI.calculate_stats(titleRecommendations)

    # Return
    return render_template("graph.html", stats=stats, appConfig=appConfig, user=getAccessPerms(), searchBar=False, searchText="Search Nothing")

@app.route("/VideoManager")
@flask_login.login_required
def VideoManager():
    userPerms = getAccessPerms()
    if userPerms["canManageVideos"]:
        return render_template("vManager.html", appConfig=appConfig, user=userPerms, searchBar=True, searchText="Search Videos")
    else:
        return {"code": 401, "msg": "Your account does not have permission to manage videos"}, 401

@app.route("/DSDemoManager")
@flask_login.login_required
def DSDemoManager():
    #db.AddDemo("0.nds", "Rythm Heaven Demo", "Play with beats")
    userPerms = getAccessPerms()
    if userPerms["canManageDSDemos"]:
        return render_template("dsManager.html", appConfig=appConfig, user=userPerms, searchBar=True, searchText="Search DS Demos")
    else:
        return {"code": 401, "msg": "Your account does not have permission to manage DS Demos"}, 401



# Run App
if __name__ == "__main__":
    app.run(
        host=appConfig["hostWeb"],
        port=appConfig["portWeb"],
        debug=appConfig["debugWeb"]
    )