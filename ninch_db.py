# ninch_db.py

import mysql.connector
import json
from typing import Optional, Dict, Any
from flask import request
import hashlib
import os

class NinchDB:
    def __init__(self, host: str, user: str, password: str, database: str):
        self.conn = mysql.connector.connect(
            host=host,
            user=user,
            password=password,
            database=database,
            autocommit=True
        )
        self.cursor = self.conn.cursor(dictionary=True, buffered=True)

    def _format_bytes(self, size):
        # 1 KB = 1024 bytes
        for unit in ['Bytes', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.2f} {unit}"
            size /= 1024.0
        return f"{size:.2f} TB"


    def query(self, sql: str, params: tuple = None):
        try:
            with self.conn.cursor(dictionary=True, buffered=True) as cursor:
                cursor.execute(sql, params)

                if sql.strip().lower().startswith("select"):
                    return cursor.fetchall()

                return cursor.rowcount

        except mysql.connector.Error as err:
            print(f"[DB ERROR] {err}")
            return None

    # ---------------Site User Management----------------
    def site_add_user(self, email: str, password: str, access_level: str = "User"):
        # Check if the email already exists
        check_sql = "SELECT id FROM site_users WHERE email = %s"
        existing = self.query(check_sql, (email,))
        if existing:
            print("[ERROR] Email already exists:", email)
            return None
        
        # Hash password (SHA-256)
        hashed_pw = hashlib.sha256(password.encode("utf-8")).hexdigest()

        # Insert new user
        insert_sql = """
            INSERT INTO site_users (email, password, accessLevel)
            VALUES (%s, %s, %s)
        """

        result = self.query(insert_sql, (email, hashed_pw, access_level))

        if result == 1:
            # Get the inserted user ID
            return self.cursor.lastrowid
        else:
            return None

    def site_verify_password(self, email: str, password: str):
        # Fetch user by email
        sql = "SELECT id, password FROM site_users WHERE email = %s"
        result = self.query(sql, (email,))

        if not result:
            # User does not exist
            return False

        stored_hash = result[0]["password"]

        # Hash the provided password
        check_hash = hashlib.sha256(password.encode("utf-8")).hexdigest()

        # Compare hashes
        return stored_hash == check_hash
    
    # --------------- Video Management ------------------
    def AddVideo(self, thumbnailFile, videoFile, isNew=True, ratingID=10,
                title="UnsetVideoTitle", titleID=0, video_type=1):

        # Video SQL
        insert_sql = """
            INSERT INTO videos 
            (isNew, rating_id, title, title_id, video_type, thumbnailFile, videoFile)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """

        params = (
            int(isNew),      # MySQL doesn't have BOOL → convert to int
            ratingID,
            title,
            titleID,
            video_type,
            thumbnailFile,
            videoFile
        )

        try:
            result = self.query(insert_sql, params)

            if result == 1:
                return self.cursor.lastrowid  # return new video ID

            return None  # insert failed

        except Exception as e:
            print(f"[DB ERROR] AddVideo failed: {e}")
            return None

    def GetAllVideos(self, limit=None):
        sql = "SELECT * FROM videos"
        params = []

        sql += " ORDER BY id DESC"

        if limit is not None:
            sql += " LIMIT %s"
            params.append(limit)

        try:
            self.cursor.execute(sql, tuple(params))
            return self.cursor.fetchall()  # List of dicts
        except Exception as e:
            print(f"[DB ERROR] GetAllVideos failed: {e}")
            return []

    def UpdateVideoByID(self, video_id, **fields):
        if not fields:
            return False  # Nothing to update

        # Build SQL dynamically
        set_clause = ", ".join(f"{key} = %s" for key in fields.keys())
        params = list(fields.values())
        params.append(video_id)

        sql = f"UPDATE videos SET {set_clause} WHERE id = %s"

        try:
            self.cursor.execute(sql, tuple(params))
            return self.cursor.rowcount > 0  # True if updated at least 1 row
        except Exception as e:
            print(f"[DB ERROR] UpdateVideoByID failed: {e}")
            return False

    def DeleteVideoByID(self, video_id):
        sql = "DELETE FROM videos WHERE id = %s"
        try:
            self.cursor.execute(sql, (video_id,))
            return self.cursor.rowcount > 0  # True if a row was deleted
        except Exception as e:
            print(f"[DB ERROR] DeleteVideoByID failed: {e}")
            return False
        
    # ----------------- DS Demo Manager ----------------
    def AddDemo(self, romFile, title="Unset DS Demo Title", subtitle="Unset DS Demo subtitle", isNew=True, ratingID=11, titleID=0):

        # DS Demo SQL
        insert_sql = """
            INSERT INTO ds_demos 
            (isNew, rating_id, title, titleid, subtitle, ROMFile)
            VALUES (%s, %s, %s, %s, %s, %s)
        """

        params = (
            int(isNew),      # MySQL doesn't have BOOL → convert to int
            ratingID,
            title,
            titleID,
            subtitle,
            romFile
        )

        try:
            result = self.query(insert_sql, params)

            if result == 1:
                return self.cursor.lastrowid  # return new DS demo ID

            return None  # insert failed

        except Exception as e:
            print(f"[DB ERROR] AddDemo failed: {e}")
            return None

    def GetAllDemos(self, limit=None):
        sql = "SELECT * FROM ds_demos"
        params = []

        sql += " ORDER BY id DESC"

        if limit is not None:
            sql += " LIMIT %s"
            params.append(limit)

        try:
            self.cursor.execute(sql, tuple(params))
            return self.cursor.fetchall()  # List of dicts
        except Exception as e:
            print(f"[DB ERROR] GetAllDemos failed: {e}")
            return []

    def GetDemoByID(self, id):
        sql = "SELECT * FROM ds_demos WHERE id = %s"

        try:
            self.cursor.execute(sql, (id,))
            return self.cursor.fetchall()[0]  # List of dicts
        except Exception as e:
            print(f"[DB ERROR] GetDemoByID failed: {e}")
            return []

    def GetDemoByTitle(self, title):
        sql = "SELECT * FROM ds_demos WHERE title = %s"

        try:
            self.cursor.execute(sql, (title,))
            return self.cursor.fetchall()[0]  # List of dicts
        except Exception as e:
            print(f"[DB ERROR] GetDemoByTitle failed: {e}")
            return []

    def UpdateDemoByID(self, video_id, **fields):
        if not fields:
            return False  # Nothing to update

        # Build SQL dynamically
        set_clause = ", ".join(f"{key} = %s" for key in fields.keys())
        params = list(fields.values())
        params.append(video_id)

        sql = f"UPDATE ds_demos SET {set_clause} WHERE id = %s"

        try:
            self.cursor.execute(sql, tuple(params))
            return self.cursor.rowcount > 0  # True if updated at least 1 row
        except Exception as e:
            print(f"[DB ERROR] UpdateDemoByID failed: {e}")
            return False

    def DeleteDemoByID(self, video_id):
        sql = "DELETE FROM ds_demos WHERE id = %s"
        try:
            self.cursor.execute(sql, (video_id,))
            return self.cursor.rowcount > 0  # True if a row was deleted
        except Exception as e:
            print(f"[DB ERROR] DeleteDemoByID failed: {e}")
            return False

    # ----------------- User Management -----------------

    def AddUser(self, serialNumber: str, region: Optional[str] = None,
                language: Optional[str] = None, channelVersion: Optional[int] = None):
        sql = """
        INSERT INTO martlink_ninch.users
        (serialNumber, region, `language`, channelVersion)
        VALUES (%s, %s, %s, %s)
        """
        self.cursor.execute(sql, (serialNumber, region, language, channelVersion))

    def GetUser(self, serialNumber: str) -> Optional[Dict[str, Any]]:
        sql = "SELECT * FROM martlink_ninch.users WHERE serialNumber = %s"
        self.cursor.execute(sql, (serialNumber,))
        return self.cursor.fetchone()

    def UpdateUser(self, serialNumber: str, updateData: Dict[str, Any]):
        if not updateData:
            return
        set_clause = ", ".join(f"{k}=%s" for k in updateData.keys())
        sql = f"UPDATE martlink_ninch.users SET {set_clause} WHERE serialNumber=%s"
        params = list(updateData.values()) + [serialNumber]
        self.cursor.execute(sql, params)

    def CheckUserExists(self, serial: str) -> bool:
        """Check if a user with the given serial number exists."""
        query = "SELECT 1 FROM martlink_ninch.users WHERE serialNumber = %s LIMIT 1"
        self.cursor.execute(query, (serial,))
        return self.cursor.fetchone() is not None
    
    def AppendRecommendation(self, submission):
        sql = """
        INSERT INTO martlink_ninch.recommendations
        (serial, age, gender, ratingPercent, appeal, mood, bestPlayedWhen, countryCode, platform, titleID, playtime, q7)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        self.cursor.execute(sql, (
            submission["serialNo"],
            submission["age"],
            submission["gender"],
            submission["rating"],
            submission["appeal"],
            submission["mood"],
            submission["bestPlayedWhen"],
            submission["countryCode"],
            submission["platform"],
            submission["initialCode"],
            submission["playtime"],
            submission["unknown_q7"]
        ))

        # Update users info
        userInfo = self.GetUser(submission["serialNo"])
        userInfo["totalRecommendedTitles"] = int(int(userInfo["totalRecommendedTitles"]) + 1)
        self.UpdateUser(submission["serialNo"], userInfo)
    
    # Get recommendation data
    def GetRecommendations(self, serial):
        sql = """
        SELECT serial, age, gender, ratingPercent, appeal, mood, bestPlayedWhen,
            countryCode, platform, titleID, playtime, q7
        FROM martlink_ninch.recommendations
        WHERE serial = %s
        """

        self.cursor.execute(sql, (serial,))
        rows = self.cursor.fetchall()

        results = []
        for row in rows:  # row is a dict
            results.append({
                "serial": row["serial"],
                "age": row["age"],
                "gender": row["gender"],
                "ratingPercent": row["ratingPercent"],
                "appeal": row["appeal"],
                "mood": row["mood"],
                "bestPlayedWhen": row["bestPlayedWhen"],
                "countryCode": row["countryCode"],
                "platform": row["platform"],
                "titleID": row["titleID"],
                "playtime": row["playtime"],
                "q7": row["q7"],
            })

        return results

    # Get recommendation data
    def GetAllRecommendations(self):
        sql = """
        SELECT serial, age, gender, ratingPercent, appeal, mood, bestPlayedWhen,
            countryCode, platform, titleID, playtime, q7
        FROM martlink_ninch.recommendations
        """

        self.cursor.execute(sql)
        rows = self.cursor.fetchall()

        results = []
        for row in rows:  # row is a dict
            results.append({
                "age": row["age"],
                "gender": row["gender"],
                "ratingPercent": row["ratingPercent"],
                "appeal": row["appeal"],
                "mood": row["mood"],
                "bestPlayedWhen": row["bestPlayedWhen"],
                "countryCode": row["countryCode"],
                "platform": row["platform"],
                "titleID": row["titleID"],
                "playtime": row["playtime"],
                "q7": row["q7"],
            })

        return results

    def GetRecommendationsByTitleID(self, titleID):
        sql = """
        SELECT serial, age, gender, ratingPercent, appeal, mood, bestPlayedWhen,
            countryCode, platform, titleID, playtime, q7
        FROM martlink_ninch.recommendations
        WHERE titleID = %s
        """

        self.cursor.execute(sql, (titleID,))
        rows = self.cursor.fetchall()

        results = []
        for row in rows:  # row is a dict
            results.append({
                "age": row["age"],
                "gender": row["gender"],
                "ratingPercent": row["ratingPercent"],
                "appeal": row["appeal"],
                "mood": row["mood"],
                "bestPlayedWhen": row["bestPlayedWhen"],
                "countryCode": row["countryCode"],
                "platform": row["platform"],
                "titleID": row["titleID"],
                "playtime": row["playtime"],
                "q7": row["q7"],
            })

        return results

    def GetRecommendationsByTitleID_info(self, titleID, ageRange, gender):
        """
        ageRange = {"min": X, "max": Y}
        Example: {"min": 13, "max": 18}
        """

        sql = """
        SELECT serial, age, gender, ratingPercent, appeal, mood, bestPlayedWhen,
            countryCode, platform, titleID, playtime, q7
        FROM martlink_ninch.recommendations
        WHERE titleID = %s
        AND age BETWEEN %s AND %s
        """

        min_age = ageRange.get("min", 0)
        max_age = ageRange.get("max", 100)

        params = [titleID, min_age, max_age]

        # Add gender filter only if specific gender selected
        if gender != "Both":
            sql += " AND gender = %s"
            params.append(gender)

        self.cursor.execute(sql, tuple(params))
        rows = self.cursor.fetchall()

        if not rows:
            return {
                "appealPercent": 255,
                "moodPercent": 255,
                "bestPlayedWhenPercent": 255,
            }

        total = len(rows)

        # Count entries toward the "positive" end of each scale
        count_gamers = 0                  # appeal: Everyone → Gamers
        count_hardcore = 0                # mood: Casual → Hardcore
        count_with_friends = 0            # bestPlayedWhen: Alone → With Friends

        for row in rows:
            if row["appeal"] == "Gamers":
                count_gamers += 1

            if row["mood"] == "Hardcore":
                count_hardcore += 1

            if row["bestPlayedWhen"] == "With Friends":
                count_with_friends += 1

        # Convert to percentages
        appealPercent = (count_gamers / total) * 100
        moodPercent = (count_hardcore / total) * 100
        bestPlayedPercent = (count_with_friends / total) * 100

        return {
            "appealPercent": int(round(appealPercent, 2)),
            "moodPercent": int(round(moodPercent, 2)),
            "bestPlayedWhenPercent": int(round(bestPlayedPercent, 2)),
        }


    def DeleteRecommendations(self, serial):
        # Count existing recommendations
        count_sql = """
            SELECT COUNT(*) AS cnt
            FROM martlink_ninch.recommendations
            WHERE serial = %s
        """
        self.cursor.execute(count_sql, (serial,))
        row = self.cursor.fetchone()

        # row may be tuple or dict depending on cursor type
        if isinstance(row, dict):
            count = int(row["cnt"])
            
            # Update users info
            userInfo = self.GetUser(serial)
            userInfo["subRecommendedTitles"] = int(int(userInfo["subRecommendedTitles"]) + count)
            self.UpdateUser(serial, userInfo)
        else:
            count = int(row[0])

            # Update users info
            userInfo = self.GetUser(serial)
            userInfo["subRecommendedTitles"] = int(int(userInfo["subRecommendedTitles"]) + count)
            self.UpdateUser(serial, userInfo)

        # Delete recommendations
        delete_sql = """
            DELETE FROM martlink_ninch.recommendations
            WHERE serial = %s
        """
        self.cursor.execute(delete_sql, (serial,))
        self.conn.commit()   # commit the delete

        return count

    # ------------------ Titles API ------------------
    # (Deprecated)

    # ------------------ Files API -------------------
    def GetNumberOfInfoFiles(self):
        folder = "Nintendo_Channel/soft/US/en/"

        total_bytes = 0
        file_count = 0

        for filename in os.listdir(folder):
            path = os.path.join(folder, filename)

            # Ignore subfolders
            if os.path.isfile(path):
                file_count += 1
                total_bytes += os.path.getsize(path)

        # Convert to human-readable string
        size_str = self._format_bytes(total_bytes)

        return {
            "fileCount": file_count,
            "totalSize": size_str
        }

    def GetNumberOfMovieFiles(self):
        folder = "mobiclip/"

        total_bytes = 0
        file_count = 0

        for filename in os.listdir(folder):
            path = os.path.join(folder, filename)

            # Ignore subfolders
            if os.path.isfile(path):
                file_count += 1
                total_bytes += os.path.getsize(path)

        # Convert to human-readable string
        size_str = self._format_bytes(total_bytes)

        return {
            "fileCount": file_count,
            "totalSize": size_str
        }

    def GetNumberOfThumbnailFiles(self):
        folder = "dlThumbs/"

        total_bytes = 0
        file_count = 0

        for filename in os.listdir(folder):
            path = os.path.join(folder, filename)

            # Ignore subfolders
            if os.path.isfile(path):
                file_count += 1
                total_bytes += os.path.getsize(path)

        # Convert to human-readable string
        size_str = self._format_bytes(total_bytes)

        return {
            "fileCount": file_count,
            "totalSize": size_str
        }

    def GetNumberOfMP4Files(self):
        folder = "dlVideos/"

        total_bytes = 0
        file_count = 0

        for filename in os.listdir(folder):
            path = os.path.join(folder, filename)

            # Ignore subfolders
            if os.path.isfile(path):
                file_count += 1
                total_bytes += os.path.getsize(path)

        # Convert to human-readable string
        size_str = self._format_bytes(total_bytes)

        return {
            "fileCount": file_count,
            "totalSize": size_str
        }

    
    # ----------------- Console Info -----------------

    def ChangeConsoleColor(self, serial: str, color: str):
        self.UpdateUser(serial, {"consoleColor": color})

    def ChangeConsoleYear(self, serial: str, year: int):
        self.UpdateUser(serial, {"consoleYear": year})

    # ----------------- Watched Videos -----------------

    def IncrementWatchedVideos(self, serial: str):
        sql = "UPDATE martlink_ninch.users SET videosWatched = videosWatched + 1 WHERE serialNumber = %s"
        self.cursor.execute(sql, (serial,))

    def SetWatchedVideos(self, serial: str, wVideos: int):
        self.UpdateUser(serial, {"watchedVideos": json.dumps(wVideos)})

    def AppendWatchedVideo(self, serial: str, vJSON: dict):
        user = self.GetUser(serial)
        if not user:
            return
        watched = json.loads(user.get("watchedVideos") or "{}")
        watched.update(vJSON)
        self.SetWatchedVideos(serial, watched)

    # ----------------- System Titles -----------------

    def SetTotalSysTitles(self, serial: str, titleCount: int):
        self.UpdateUser(serial, {"totalTitlesOnSystem": titleCount})

    def AppendSystemTitle(self, serial: str, titleID: str):
        user = self.GetUser(serial)
        if not user:
            return
        raw_data = user.get("systemTitleData") or "{}"
        
        # Strip extra quotes if present
        if raw_data.startswith('"') and raw_data.endswith('"'):
            raw_data = raw_data[1:-1]
        
        try:
            sys_titles = json.loads(raw_data)
        except json.JSONDecodeError:
            sys_titles = {}
        
        sys_titles[titleID] = True
        self.UpdateUser(serial, {"systemTitleData": json.dumps(sys_titles)})


    def RemoveSystemTitle(self, serial: str, titleID: str):
        user = self.GetUser(serial)
        if not user:
            return
        sys_titles = json.loads(user.get("systemTitleData") or "{}")
        if titleID in sys_titles:
            del sys_titles[titleID]
        self.UpdateUser(serial, {"systemTitleData": json.dumps(sys_titles)})

    # ----------------- Language & Region -----------------

    def ChangeLanguage(self, serial: str, lang: str):
        self.UpdateUser(serial, {"language": lang})

    def ChangeRegion(self, serial: str, reg: str):
        self.UpdateUser(serial, {"region": reg})

    # ----------------- Activity -----------------

    def AppendActivity(self, serial: str, activityJSON: dict):
        user = self.GetUser(serial)
        if not user:
            return

        raw_data = user.get("activityLog") or "{}"
        
        # Remove extra quotes if they exist
        if isinstance(raw_data, str) and raw_data.startswith('"') and raw_data.endswith('"'):
            raw_data = raw_data[1:-1]

        try:
            activity_log = json.loads(raw_data)
            if not isinstance(activity_log, dict):
                activity_log = {}
        except json.JSONDecodeError:
            activity_log = {}

        # Merge new activity
        activity_log.update(activityJSON)
        self.UpdateUser(serial, {"activityLog": json.dumps(activity_log)})

    # ----------------- Cleanup -----------------

    def close(self):
        self.cursor.close()
        self.conn.close()
