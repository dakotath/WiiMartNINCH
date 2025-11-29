import binascii
import glob
import json
import os
import struct
import sys
import textwrap
import requests
import lxml.etree as et
import zipfile
from PIL import Image
# from ninfile2 import GameTDB

import json
from ninch_db import NinchDB

# Load config
config = {}
with open("siteconfig.json", "r") as sConfig:
    config = json.loads(sConfig.read())

db = NinchDB(host=config["dbHost"], user=config["dbUser"], password=config["dbPass"], database=config["dbName"])

class GameTDB:
    def __init__(self, cache):
        self.databases = {
            "Wii": ["wii", None],
            "3DS": ["3ds", None],
            "NDS": ["ds", None],
            "WiiU": ["wiiu", None],
            "Switch": ["switch", None],
        }
        #self.download()

    def download(self):
        for k, v in self.databases.items():
            print("Downloading {} Database from GameTDB...".format(k))
            filename = v[0] + "tdb"
            if not os.path.exists("gametdb/" + filename + ".xml"):
                url = "https://www.gametdb.com/{}".format(filename + ".zip")
                # It's blocked for the "python-requests" user-agent to encourage setting a different user-agent for different apps, to get an idea of the origin of the requests. (according to the GameTDB admin).
                r = requests.get(
                    url, headers={"User-Agent": "Nintendo Channel Info Downloader"}
                )
                open("gametdb/" + filename + ".zip", "wb").write(r.content)
                self.zip = zipfile.ZipFile(filename + ".zip")
                self.zip.extractall(".")
                self.zip.close()

    def parse(self):
        for k, v in self.databases.items():
            filename = v[0] + "tdb"

            print("Loading {}...".format(k))
            v[1] = et.parse("gametdb/" + filename + ".xml")

        return self.databases

def u8(data):
    if not 0 <= data <= 255:
        print("u8 out of range: %s" % data, "INFO")
        data = 0
    return struct.pack(">B", data)


def u16(data):
    if not 0 <= data <= 65535:
        print("u16 out of range: %s" % data, "INFO")
        data = 0
    return struct.pack(">H", data)


def u32(data):
    if not 0 <= data <= 4294967295:
        print("u32 out of range: %s" % data, "INFO")
        data = 0
    return struct.pack(">I", data)


def enc(text, length):
    if len(text) > length:
        print("Error: Text too long.")
    return text.encode("utf-16be").ljust(length, b"\0")[:length]


if len(sys.argv) != 3:
    print("Usage: info.py <platform> <title id>")
    sys.exit(1)
elif len(sys.argv[2]) != 4 and len(sys.argv[2]) != 5:
    print("Error: Title ID must be 4 or 5 characters.")
    sys.exit(1)


class MakeInfo:
    def __init__(self, databases):
        self.header = {}
        self.databases = databases

        self.make_header()
        self.write_gametdb_info()
        self.write_jpegs()
        self.write_times_played()
        self.write_recommendations_table(sys.argv[2])
        #self.write_people_who_liked_this_also_liked_table()
        self.write_videos_table()
        #self.write_demos_table()
        self.write_file()

        print("Completed Successfully")

    def offset_count(self):
        """
        This function returns the offset of where the selected table is
        """
        return sum(len(values) for values in list(self.header.values()) if values)

    def make_header(self):
        self.header["unknown"] = u16(0)
        self.header["version"] = u8(6)
        self.header["unknown_region"] = u8(2)
        self.header["filesize"] = u32(0)
        self.header["crc32"] = u32(0)
        self.header["dllistid"] = u32(0)
        self.header["country_code"] = u32(49)
        self.header["language_code"] = u32(1)
        self.header["ratings_table_offset"] = u32(0)
        self.header["times_played_table_offset"] = u32(0)
        self.header["people_who_liked_this_also_liked_entry_number"] = u32(1)
        self.header["people_who_liked_this_also_liked_table_offset"] = u32(0)
        self.header["related_titles_entry_number"] = u32(1)
        self.header["related_titles_table_offset"] = u32(0)
        self.header["videos_entry_number"] = u32(1)
        self.header["videos_table_offset"] = u32(0)
        self.header["demos_entry_number"] = u32(1)
        self.header["demos_table_offset"] = u32(0)
        self.header["unknown_2"] = u32(0) * 2
        self.header["picture_offset"] = u32(0)
        self.header["picture_size"] = u32(0)
        self.header["unknown_3"] = u32(0)
        self.header["rating_picture_offset"] = u32(0)
        self.header["rating_picture_size"] = u32(0)
        for i in range(1, 8):
            self.header["rating_detail_picture_%s_offset" % i] = u32(0)
            self.header["rating_detail_picture_%s_size" % i] = u32(0)
        self.header["unknown_4"] = u32(0) * 2
        self.header["soft_id"] = u32(0)
        self.header["game_id"] = u32(0)
        self.header["platform_flag"] = u8(0)
        self.header["company_id"] = u32(2)
        self.header["unknown_5"] = u16(1)
        self.header["unknown_6"] = u16(1)
        self.header["unknown_7"] = u8(1)
        self.header["wii_shop_channel_button_flag"] = u8(1)
        self.header["purchase_button_flag"] = u8(0)
        self.header["release_year"] = u16(0)
        self.header["release_month"] = u8(0)
        self.header["release_day"] = u8(0)
        self.header["shop_points"] = u32(0)
        # Seems to have enabled
        self.header["unknown_8_0"] = u8(4)
        self.header["unknown_8_1"] = u8(1)
        self.header["unknown_8_2"] = u8(0)
        self.header["unknown_8_3"] = u8(4)
        self.header["wii_remote_flag"] = u8(0)
        self.header["nunchuk_flag"] = u8(0)
        self.header["classic_controller_flag"] = u8(0)
        self.header["gamecube_controller_flag"] = u8(0)
        self.header["mii_flag"] = u8(0)
        self.header["online_flag"] = u8(0)
        self.header["wiiconnect24_flag"] = u8(0)
        self.header["nintendo_wifi_connection_flag"] = u8(0)
        self.header["downloadable_content_flag"] = u8(0)
        self.header["wireless_play_flag"] = u8(0)
        self.header["download_play_flag"] = u8(0)
        self.header["touch_generations_flag"] = u8(0)
        self.header["language_chinese_flag"] = u8(0)
        self.header["language_korean_flag"] = u8(0)
        self.header["language_japanese_flag"] = u8(0)
        self.header["language_english_flag"] = u8(0)
        self.header["language_french_flag"] = u8(0)
        self.header["language_spanish_flag"] = u8(0)
        self.header["language_german_flag"] = u8(0)
        self.header["language_italian_flag"] = u8(0)
        self.header["language_dutch_flag"] = u8(0)
        for i in range(1, 11):
            self.header["unknown_9_%s" % i] = u8(0)
        self.header["title"] = b"\0" * 62
        self.header["subtitle"] = b"\0" * 62
        self.header["short_title"] = b"\0" * 62
        for i in range(1, 4):
            self.header["description_text_%s" % i] = b"\0" * 82
        self.header["genre_text"] = b"\0" * 58
        self.header["players_text"] = b"\0" * 82
        self.header["peripherals_text"] = b"\0" * 88
        self.header["unknown_10"] = b"\0" * 80
        self.header["disclaimer_text"] = b"\0" * 4800
        self.header["unknown_11"] = u8(9)
        self.header["distribution_date_text"] = b"\0" * 82
        self.header["wii_points_text"] = b"\0" * 82
        for i in range(1, 11):
            # Write 42 2-byte headers
            self.header["custom_field_text_%s" % i] = b"\0" * 82
        
    # Times Played
    def write_times_played(self):
        # Get offset
        ofs = self.offset_count()
        self.header["times_played_table_offset"] = u32(ofs)
        print(ofs)

        # Write a single blank
        self.header["timesPlayer_TotalTimePlayed"] = u32(7654321)
        self.header["timesPlayed_TimeSpentPlayingPerPerson"] = u32(7654321)
        self.header["timesPlayed_TotalTimesPlayed"] = u32(7654321)
        self.header["timesPlayed_TimesPlayedPerPerson"] = u32(7654321)
    
    # Write video titles
    def write_videos_table(self):
        self.header[f"videos_table_offset"] = u32(self.offset_count())
        for i in range(0, 5):
            self.header[f"videos_{i}table_videoID"] = u32(1) # Video ID
            self.header[f"videos_{i}table_unknown1"] = u8(0) # Video ID
            self.header[f"videos_{i}table_unknown2"] = u16(0) # Video ID
            self.header[f"videos_{i}table_unknown3"] = u16(0) # Video ID
            self.header[f"videos_{i}table_unknown4"] = u16(0) # Video ID
            self.header[f"videos_{i}table_unknown5"] = u16(0) # Video ID
            self.header[f"videos_{i}table_unknown6"] = u16(0) # Video ID
            self.header[f"videos_{i}table_unknown7"] = u16(0) # Video ID
            self.header[f"videos_{i}table_unknown8"] = u16(0) # Video ID
            self.header[f"videos_{i}table_unknown9"] = u16(0) # Video ID
            self.header[f"videos_{i}table_unknown10"] = u16(0) # Video ID
            self.header[f"videos_{i}table_rentry2"] = "UnfinishedDevelopment".encode('utf-16-be')
            self.header[f"videos_{i}table_unknown11"] = u8(0) # Video ID

    
    # Write demos table
    def write_demos_table(self):
        self.header["demos_table_offset"] = u32(self.offset_count())
        self.header["demos_table_rentry1"] = u32(1163149640)
        self.header["demos_table_rentry2"] = u32(1163149640)
        self.header["demos_table_rentry3"] = u32(1163149640)
        self.header["demos_table_rentry4"] = u32(1163149640)
        self.header["demos_table_rentry5"] = u32(1163149640)
        self.header["demos_table_rentry6"] = u32(1163149640)
        self.header["demos_table_rentry7"] = u32(1163149640)
        self.header["demos_table_rentry8"] = u32(1163149640)
    
    # Write related titles
    def write_related_titles(self):
        self.header["related_titles_table_offset"] = u32(self.offset_count())
        self.header["related_titles_table_offset_rentry1"] = u32(1163149640)
        self.header["related_titles_table_offset_rentry2"] = u32(1163149640)
        self.header["related_titles_table_offset_rentry3"] = u32(1163149640)
        self.header["related_titles_table_offset_rentry4"] = u32(1163149640)
        self.header["related_titles_table_offset_rentry5"] = u32(1163149640)
        self.header["related_titles_table_offset_rentry6"] = u32(1163149640)
        self.header["related_titles_table_offset_rentry7"] = u32(1163149640)
        self.header["related_titles_table_offset_rentry8"] = u32(1163149640)

    # people_who_liked_this_also_liked_table
    def write_people_who_liked_this_also_liked_table(self):
        self.header["people_who_liked_this_also_liked_table_offset"] = u32(self.offset_count())
        self.header["people_who_liked_this_also_liked_table_rentry1"] = u32(1163149640)
        self.header["people_who_liked_this_also_liked_table_rentry2"] = u32(1163149640)
        self.header["people_who_liked_this_also_liked_table_rentry3"] = u32(1163149640)
        self.header["people_who_liked_this_also_liked_table_rentry4"] = u32(1163149640)
        self.header["people_who_liked_this_also_liked_table_rentry5"] = u32(1163149640)
        self.header["people_who_liked_this_also_liked_table_rentry6"] = u32(1163149640)
        self.header["people_who_liked_this_also_liked_table_rentry7"] = u32(1163149640)
        self.header["people_who_liked_this_also_liked_table_rentry8"] = u32(1163149640)
        
    # Recommendations table
    def write_recommendations_table(self, titleID):
        self.header["ratings_table_offset"] = u32(self.offset_count())
        # 3 cats of ages, 8 values for each
        # Categories:
        #   1. Both
        #   2. Male
        #   3. Female
        # Age Filters
        #   1. All Ages
        #   2. Less than 13 Years Old
        #   3. 13-18 Years Old
        #   4. 19-24 Years Old
        #   5. 25-34 Years Old
        #   6. 35-44 Years Old
        #   7. 45-54 Years Old
        #   8. 55+ Years Old
        # TODO: Get title data from database.
        self.header[f"recommendations_1)_arall_everyoneBoth"] =       u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 0, "max": 100}, "Both")["appealPercent"])
        self.header[f"recommendations_2)_aru13_everyoneBoth"] =       u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 0, "max": 13}, "Both")["appealPercent"])
        self.header[f"recommendations_3)_ar13-18_everyoneBoth"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 13, "max": 18}, "Both")["appealPercent"])
        self.header[f"recommendations_4)_ar19-24_everyoneBoth"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 19, "max": 24}, "Both")["appealPercent"])
        self.header[f"recommendations_5)_ar25-34_everyoneBoth"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 25, "max": 34}, "Both")["appealPercent"])
        self.header[f"recommendations_6)_ar35-44_everyoneBoth"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 35, "max": 44}, "Both")["appealPercent"])
        self.header[f"recommendations_7)_ar45-54_everyoneBoth"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 45, "max": 54}, "Both")["appealPercent"])
        self.header[f"recommendations_8)_ar55plus_everyoneBoth"] =    u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 55, "max": 100}, "Both")["appealPercent"])
        self.header[f"recommendations_9)_arall_everyoneMale"] =       u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 0, "max": 100}, "Male")["appealPercent"])
        self.header[f"recommendations_)_aru13_everyoneMale"] =       u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 0, "max": 13}, "Male")["appealPercent"])
        self.header[f"recommendations_)_ar13-18_everyoneMale"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 13, "max": 18}, "Male")["appealPercent"])
        self.header[f"recommendations_)_ar19-24_everyoneMale"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 19, "max": 24}, "Male")["appealPercent"])
        self.header[f"recommendations_)_ar25-34_everyoneMale"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 25, "max": 34}, "Male")["appealPercent"])
        self.header[f"recommendations_)_ar35-44_everyoneMale"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 35, "max": 44}, "Male")["appealPercent"])
        self.header[f"recommendations_)_ar45-54_everyoneMale"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 45, "max": 54}, "Male")["appealPercent"])
        self.header[f"recommendations_)_ar55plus_everyoneMale"] =    u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 55, "max": 100}, "Male")["appealPercent"])
        self.header[f"recommendations_)_arall_everyoneFemale"] =       u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 0, "max": 100}, "Female")["appealPercent"])
        self.header[f"recommendations_)_aru13_everyoneFemale"] =       u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 0, "max": 13}, "Female")["appealPercent"])
        self.header[f"recommendations_)_ar13-18_everyoneFemale"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 13, "max": 18}, "Female")["appealPercent"])
        self.header[f"recommendations_)_ar19-24_everyoneFemale"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 19, "max": 24}, "Female")["appealPercent"])
        self.header[f"recommendations_)_ar25-34_everyoneFemale"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 25, "max": 34}, "Female")["appealPercent"])
        self.header[f"recommendations_)_ar35-44_everyoneFemale"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 35, "max": 44}, "Female")["appealPercent"])
        self.header[f"recommendations_)_ar45-54_everyoneFemale"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 45, "max": 54}, "Female")["appealPercent"])
        self.header[f"recommendations_)_ar55plus_everyoneFemale"] =    u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 55, "max": 100}, "Female")["appealPercent"])
        self.header[f"recommendations_)_arall_casualBoth"] =       u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 0, "max": 100}, "Both")["moodPercent"])
        self.header[f"recommendations_)_aru13_casualBoth"] =       u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 0, "max": 13}, "Both")["moodPercent"])
        self.header[f"recommendations_)_ar13-18_casualBoth"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 13, "max": 18}, "Both")["moodPercent"])
        self.header[f"recommendations_)_ar19-24_casualBoth"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 19, "max": 24}, "Both")["moodPercent"])
        self.header[f"recommendations_)_ar25-34_casualBoth"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 25, "max": 34}, "Both")["moodPercent"])
        self.header[f"recommendations_)_ar35-44_casualBoth"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 35, "max": 44}, "Both")["moodPercent"])
        self.header[f"recommendations_)_ar45-54_casualBoth"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 45, "max": 54}, "Both")["moodPercent"])
        self.header[f"recommendations_)_ar55plus_casualBoth"] =    u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 55, "max": 100}, "Both")["moodPercent"])
        self.header[f"recommendations_)_arall_casualMale"] =       u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 0, "max": 100}, "Male")["moodPercent"])
        self.header[f"recommendations_)_aru13_casualMale"] =       u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 0, "max": 13}, "Male")["moodPercent"])
        self.header[f"recommendations_)_ar13-18_casualMale"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 13, "max": 18}, "Male")["moodPercent"])
        self.header[f"recommendations_)_ar19-24_casualMale"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 19, "max": 24}, "Male")["moodPercent"])
        self.header[f"recommendations_)_ar25-34_casualMale"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 25, "max": 34}, "Male")["moodPercent"])
        self.header[f"recommendations_)_ar35-44_casualMale"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 35, "max": 44}, "Male")["moodPercent"])
        self.header[f"recommendations_)_ar45-54_casualMale"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 45, "max": 54}, "Male")["moodPercent"])
        self.header[f"recommendations_)_ar55plus_casualMale"] =    u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 55, "max": 100}, "Male")["moodPercent"])
        self.header[f"recommendations_)_arall_casualFemale"] =       u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 0, "max": 100}, "Female")["moodPercent"])
        self.header[f"recommendations_)_aru13_casualFemale"] =       u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 0, "max": 13}, "Female")["moodPercent"])
        self.header[f"recommendations_)_ar13-18_casualFemale"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 13, "max": 18}, "Female")["moodPercent"])
        self.header[f"recommendations_)_ar19-24_casualFemale"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 19, "max": 24}, "Female")["moodPercent"])
        self.header[f"recommendations_)_ar25-34_casualFemale"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 25, "max": 34}, "Female")["moodPercent"])
        self.header[f"recommendations_)_ar35-44_casualFemale"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 35, "max": 44}, "Female")["moodPercent"])
        self.header[f"recommendations_)_ar45-54_casualFemale"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 45, "max": 54}, "Female")["moodPercent"])
        self.header[f"recommendations_)_ar55plus_casualFemale"] =    u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 55, "max": 100}, "Female")["moodPercent"])
        self.header[f"recommendations_)_arall_playerBoth"] =       u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 0, "max": 100}, "Both")["bestPlayedWhenPercent"])
        self.header[f"recommendations_)_aru13_playerBoth"] =       u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 0, "max": 13}, "Both")["bestPlayedWhenPercent"])
        self.header[f"recommendations_)_ar13-18_playerBoth"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 13, "max": 18}, "Both")["bestPlayedWhenPercent"])
        self.header[f"recommendations_)_ar19-24_playerBoth"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 19, "max": 24}, "Both")["bestPlayedWhenPercent"])
        self.header[f"recommendations_)_ar25-34_playerBoth"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 25, "max": 34}, "Both")["bestPlayedWhenPercent"])
        self.header[f"recommendations_)_ar35-44_playerBoth"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 35, "max": 44}, "Both")["bestPlayedWhenPercent"])
        self.header[f"recommendations_)_ar45-54_playerBoth"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 45, "max": 54}, "Both")["bestPlayedWhenPercent"])
        self.header[f"recommendations_)_ar55plus_playerBoth"] =    u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 55, "max": 100}, "Both")["bestPlayedWhenPercent"])
        self.header[f"recommendations_)_arall_playerMale"] =       u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 0, "max": 100}, "Male")["bestPlayedWhenPercent"])
        self.header[f"recommendations_)_aru13_playerMale"] =       u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 0, "max": 13}, "Male")["bestPlayedWhenPercent"])
        self.header[f"recommendations_)_ar13-18_playerMale"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 13, "max": 18}, "Male")["bestPlayedWhenPercent"])
        self.header[f"recommendations_)_ar19-24_playerMale"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 19, "max": 24}, "Male")["bestPlayedWhenPercent"])
        self.header[f"recommendations_)_ar25-34_playerMale"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 25, "max": 34}, "Male")["bestPlayedWhenPercent"])
        self.header[f"recommendations_)_ar35-44_playerMale"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 35, "max": 44}, "Male")["bestPlayedWhenPercent"])
        self.header[f"recommendations_)_ar45-54_playerMale"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 45, "max": 54}, "Male")["bestPlayedWhenPercent"])
        self.header[f"recommendations_)_ar55plus_playerMale"] =    u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 55, "max": 100}, "Male")["bestPlayedWhenPercent"])
        self.header[f"recommendations_)_arall_playerFemale"] =       u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 0, "max": 100}, "Female")["bestPlayedWhenPercent"])
        self.header[f"recommendations_)_aru13_playerFemale"] =       u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 0, "max": 13}, "Female")["bestPlayedWhenPercent"])
        self.header[f"recommendations_)_ar13-18_playerFemale"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 13, "max": 18}, "Female")["bestPlayedWhenPercent"])
        self.header[f"recommendations_)_ar19-24_playerFemale"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 19, "max": 24}, "Female")["bestPlayedWhenPercent"])
        self.header[f"recommendations_)_ar25-34_playerFemale"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 25, "max": 34}, "Female")["bestPlayedWhenPercent"])
        self.header[f"recommendations_)_ar35-44_playerFemale"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 35, "max": 44}, "Female")["bestPlayedWhenPercent"])
        self.header[f"recommendations_)_ar45-54_playerFemale"] =     u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 45, "max": 54}, "Female")["bestPlayedWhenPercent"])
        self.header[f"recommendations_)_ar55plus_playerFemale"] =    u8(db.GetRecommendationsByTitleID_info(titleID, {"min": 55, "max": 100}, "Female")["bestPlayedWhenPercent"])

        for j in range(3):
            for k in range(8):
                self.header[f"recommendations_{j}-{k}_medals"] = u8(50)
        
        
    def write_gametdb_info(self):
        for s in self.databases[sys.argv[1]][1].findall("game"):
            if (
                sys.argv[1] == "Switch"
                and s.find("id").text == sys.argv[2]
                or s.find("id").text[:4] == sys.argv[2]
                and s.find("type") != "CUSTOM"
            ):
                print("Found {}!".format(sys.argv[2]))

                for c in self.databases["Wii"][1].findall("companies"):
                    for i, company in enumerate(c.findall("company")):
                        # Firstly, we will try to find the company by the company code.
                        # This method will only work for disc games. As such, methods below exist
                        if s.find("id").text[4:] != "":
                            if s.find("id").text[4:] == company.get("code"):
                                id = company.get("code").encode()
                                id = int(id.hex(), base=16)
                                self.header["company_id"] = u32(id)
                                break

                        # If None we will default to Nintendo as well
                        if s.find("publisher").text is None:
                            self.header["company_id"] = u32(0x3031)
                            break
                        if company.get("name") in s.find("publisher").text:
                            id = company.get("code").encode()
                            id = int(id.hex(), base=16)
                            self.header["company_id"] = u32(id)
                            break

                self.header["game_id"] = sys.argv[2].encode("utf-8")[:4]

                # Get the game type
                game_type = {
                    "3DS": {
                        None: 0x12,
                        "3DS": 0x12,
                        "3DSWare": 0x13,
                        "New3DS": 0x18,
                        "New3DSWare": 0x19,
                        "VC-NES": 0x1A,
                        "VC-GB": 0x1B,
                        "VC-GBC": 0x1C,
                        "VC-GBA": 0x1D,
                        "VC-GG": 0x1E,
                    },
                    "NDS": {
                        None: 0x0A,
                        "DS": 0x0A,
                        "DSi": 0x10,
                        "DSiWare": 0x11,
                    },
                    "Switch": {
                        None: 0x17,
                        "Switch": 0x17,
                        "eShop": 0x27,
                    },
                    "Wii": {
                        None: 0x01,
                        "Wii": 0x01,
                        "Channel": 0x02,
                        "WiiWare": 0x0B,
                        "VC-NES": 0x03,
                        "VC-SNES": 0x04,
                        "VC-N64": 0x05,
                        "VC-SMS": 0x0C,
                        "VC-MD": 0x07,
                        "VC-PCE": 0x06,
                        "VC-NEOGEO": 0x08,
                        "VC-Arcade": 0x0E,
                        "VC-C64": 0x0D,
                        "VC-MSX": 0x28,
                    },
                    "WiiU": {
                        None: 0x15,
                        "WiiU": 0x15,
                        "eShop": 0x16,
                        "VC-NES": 0x1F,
                        "VC-SNES": 0x20,
                        "VC-N64": 0x21,
                        "VC-GBA": 0x22,
                        "VC-DS": 0x23,
                        "VC-PCE": 0x24,
                        "VC-MSX": 0x25,
                        "Channel": 0x26,
                    }
                }  # The XML returns None for disc games when we query the type.
                if s.find("type").text in game_type[sys.argv[1]]:
                    if s.find("type").text == "WiiU" or s.find("type").text == "Switch":
                        self.header["platform_flag"] = u8(0)
                    else:
                        self.header["platform_flag"] = u8(
                            game_type[sys.argv[1]][s.find("type").text]
                        )
                else:
                    print("Could not find game type")
                    sys.exit(1)

                self.header["purchase_button_flag"] = u8(
                    1
                )  # we'll make it go to gametdb
                # Some games, more notably DSiWare and some 3DS games do not have a release date in the xml.
                # Due to this, we must set defaults in the case of no date.
                if s.find("date").get("year") == "":
                    release_year = 65535
                else:
                    release_year = s.find("date").get("year")
                if s.find("date").get("month") == "":
                    release_month = 255
                else:
                    release_month = s.find("date").get("month")
                if s.find("date").get("day") == "":
                    release_day = 255
                else:
                    release_day = s.find("date").get("day")

                self.header["release_year"] = u16(int(release_year))
                self.header["release_month"] = u8(int(release_month) - 1)
                self.header["release_day"] = u8(int(release_day))

                controllers = {
                    "wiimote": "wii_remote",
                    "nunchuk": "nunchuk",
                    "classiccontroller": "classic_controller",
                    "gamecube": "gamecube_controller",
                    "mii": "mii",
                }
                controllers2 = {
                    "wheel": "Wii Wheel",
                    "balanceboard": "Wii Balance Board",
                    "wiispeak": "Wii Speak",
                    "microphone": "Microphone",
                    "guitar": "Guitar",
                    "drums": "Drums",
                    "dancepad": "Dance Pad",
                    "keyboard": "Keyboard",
                    "udraw": "uDraw",
                }

                other_peripherals = False

                for controller in s.find("input").findall("control"):
                    if controller.get("type") in controllers:
                        self.header[
                            "{}_flag".format(controllers[controller.get("type")])
                        ] = u8(1)
                    elif controller.get("type") in controllers2:
                        if not other_peripherals:
                            self.header["peripherals_text"] = ""

                        if (
                            sys.argv[1] != "Wii"
                            and controllers2[controller.get("type")] == "Wii Wheel"
                        ):
                            self.header["peripherals_text"] + "Wheel" + ", "
                        else:
                            self.header["peripherals_text"] += (
                                controllers2[controller.get("type")] + ", "
                            )

                        other_peripherals = True

                if other_peripherals:
                    # find a way to get rid of the "ZZ" part later
                    self.header["peripherals_text"] = enc(
                        "ZZ" + self.header["peripherals_text"][:-2], 88
                    )

                for feature in s.find("wi-fi").findall("feature"):
                    if "online" in feature.text:
                        self.header["online_flag"] = u8(1)
                        self.header["nintendo_wifi_connection_flag"] = u8(1)

                # what languages does this game support?
                languages = {
                    "ZHCN": "chinese",
                    "KO": "korean",
                    "JA": "japanese",
                    "EN": "english",
                    "FR": "french",
                    "ES": "spanish",
                    "DE": "german",
                    "IT": "italian",
                    "NL": "dutch",
                }
                languages_list = s.find("languages").text.split(",")

                for l in languages.keys():
                    if l in languages_list:
                        self.header["language_{}_flag".format(languages[l])] = u8(1)

                # write the synopsis, and text wrap it properly
                try:
                    wrap = textwrap.wrap(
                        s.find("locale", {"lang": "EN"}).find("synopsis").text, 40
                    )

                    if len(wrap) <= 4:
                        text_type = (
                            "description"  # put the synopsis at the top of the page
                        )
                    else:
                        text_type = (
                            "custom_field"  # put the synopsis in the middle of the page
                        )

                    # let's shorten the synopsis until it fits

                    synopsis_text = (
                        s.find("locale", {"lang": "EN"})
                        .find("synopsis")
                        .text[:400]
                        .replace("\n", "")
                        .replace("  ", " ")
                        .split(".")
                    )

                    if (
                        len(s.find("locale", {"lang": "EN"}).find("synopsis").text)
                        > 400
                    ):
                        try:
                            synopsis_text = synopsis_text[:-1]
                            synopsis_text[-1] += "."
                        except:
                            pass

                    i = len("".join(textwrap.wrap(". ".join(synopsis_text), 40))) + 1
                    j = len(synopsis_text)

                    while i > 11:
                        j -= 1
                        sentences = ". ".join(synopsis_text[:j])
                        if len(sentences) != 0:
                            sentences += "."
                        wrap = textwrap.wrap(sentences, 40)
                        i = len(wrap)

                    i = 1

                    for w in wrap:
                        self.header["{}_text_{}".format(text_type, i)] = enc(w, 82)
                        i += 1
                        if i == 10 and len(wrap) > 10:
                            self.header["{}_text_{}".format(text_type, i)] += b"..."
                            break
                except AttributeError:
                    pass

                self.header["title"] = title = (
                    s.find("locale", {"lang": "EN"}).find("title").text
                )

                # make separator in game name have a subtitle too

                if ": " in self.header["title"]:
                    self.header["title"] = title.split(": ")[0]
                    self.header["subtitle"] = enc(title.split(": ")[1], 62)

                elif " - " in self.header["title"]:
                    self.header["title"] = title.split(" - ")[0]
                    self.header["subtitle"] = enc(title.split(" - ")[1], 62)

                self.header["title"] = enc(self.header["title"], 62)

                try:
                    self.header["genre_text"] = enc(
                        s.find("genre").text.title().replace(",", ", "), 58
                    )

                except AttributeError:
                    pass

                players_local = s.find("input").get("players")
                players_online = s.find("wi-fi").get("players")

                if sys.argv[1] == "Wii":
                    self.header["players_text"] = players_local

                    if players_local != "1":
                        self.header["players_text"] += "s"

                    """if players_online != "0":
                        self.header["players_text"] += " (Local), " + \
                                                          players_online + \
                                                              " (Online)"""

                    self.header["players_text"] = enc(self.header["players_text"], 82)

                self.header["disclaimer_text"] = enc(
                    'Game information is provided by GameTDB. Press the\n"Purchase" button to get redirected '
                    "to the GameTDB page.",
                    4800,
                )

                title_id = s.find("id").text

                # Download cover and convert to JPEG
                print("Downloading cover art...")
                url = f"https://art.gametdb.com/ds/box/US/{title_id}.png"
                if sys.argv[1] == "Wii":
                    url = f"https://art.gametdb.com/wii/cover/US/{title_id}.png"
                if sys.argv[1] == "WiiU":
                    url = f"https://art.gametdb.com/wiiu/cover/US/{title_id}.jpg"
                if sys.argv[1] == "3DS":
                    url = f"https://art.gametdb.com/3ds/box/US/{title_id}.png"

                r = requests.get(
                    url, headers={"User-Agent": "Nintendo Channel Info Downloader"})

                # Save PNG
                png_path = f"covers/{sys.argv[1]}/US/{title_id}.png"
                jpg_path = f"covers/{sys.argv[1]}/US/{title_id}.jpg"
                print(png_path)
                with open(png_path, "wb") as f:
                    f.write(r.content)

                # Grab the cover image, and resize and center it
                img = Image.new(mode="RGB", size=(384, 384), color=(255, 255, 255))
                cover_img = Image.open(f"covers/{sys.argv[1]}/US/{title_id}.png")
                cover_img_w, cover_img_h = cover_img.size
                if sys.argv[1] != "3DS" and sys.argv[1] != "NDS":
                    cover_img_resized = cover_img.resize(
                        (int(cover_img_w * (384 / cover_img_h)), 384)
                    )
                else:
                    cover_img_resized = cover_img.resize(
                        (384, int(cover_img_h * (384 / cover_img_w)))
                    )
                cover_img_w, cover_img_h = cover_img_resized.size
                cover_rgb_img = img.convert("RGB")
                offset = ((384 - cover_img_w) // 2, (384 - cover_img_h) // 2)
                img.paste(cover_img_resized, offset)
                img.save(jpg_path)

                return

        print("Error: Could not find {}.".format(sys.argv[2]))
        sys.exit(1)

    def write_jpegs(self):
        game_id = sys.argv[2]

        if len(glob.glob(f"{sys.argv[1]}-{game_id}*")) > 0:
            with open(glob.glob(f"{sys.argv[1]}-{game_id}*")[0], "rb") as cover:
                self.header["picture_offset"] = u32(self.offset_count())
                self.header["coverArt"] = cover.read()
                cover.seek(0, os.SEEK_END)
                self.header["picture_size"] = u32(cover.tell())

        # TODO: Figure out the ratings so I can write the correct images
        with open("ratings/ESRB/E-small.jpg", "rb") as rating:
            self.header["rating_picture_offset"] = u32(self.offset_count())
            self.header["ratingArt"] = rating.read()
            rating.seek(0, os.SEEK_END)
            self.header["rating_picture_size"] = u32(rating.tell())

        """with open("ratings/ESRB/rating.jpg", "rb") as detailed:
            self.header["rating_detail_picture_1_offset"] = u32(self.offset_count())
            self.header["detailed_rating_picture"] = detailed.read()
            detailed.seek(0, os.SEEK_END)
            self.header["rating_detail_picture_1_size"] = u32(detailed.tell())"""

        if os.path.exists(f"{sys.argv[1]}-{game_id}.jpg"):
            os.remove(f"{sys.argv[1]}-{game_id}.jpg")

    def write_file(self):
        self.header["filesize"] = u32(self.offset_count())
        id = int(binascii.hexlify(sys.argv[2][:4].encode("utf-8")).decode("utf-8"), 16)

        if sys.argv[1] == "NDS":
            id ^= 0x22222222

        elif sys.argv[1] == "3DS":
            id ^= 0x33333333

        elif sys.argv[1] == "WiiU":
            id ^= 0x44444444

        elif sys.argv[1] == "Switch":
            id ^= 0x55555555

        filename = str(id) + ".info"

        if os.path.exists(filename + "-1"):
            os.remove(filename + "-1")

        if os.path.exists(filename):
            os.remove(filename)

        self.writef = open(filename + "-1", "ab")

        for values in self.header.values():
            self.writef.write(values)

        self.writef.close()

        self.readf = open(filename + "-1", "rb")

        read = self.readf.read()

        self.writef2 = open("./soft/US/en/" + filename, "wb")

        self.writef2.write(read)
        self.writef2.seek(8)
        self.writef2.write(
            binascii.unhexlify(format(binascii.crc32(read) & 0xFFFFFFFF, "08x"))
        )

        os.remove(filename + "-1")

        self.writef2.close()


MakeInfo(GameTDB(True).parse())
