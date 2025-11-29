# popularTitleFetcher.py
# (C)2025 Dakota Thorpe
# Recommendations API

import json
from ninch_db import NinchDB
from collections import Counter

# Recommendations API
class RecommendationsAPI:
    def __init__(self):
        print("Using Recommendations API for ProjectMario360")

        # Load config
        config = {}
        with open("siteconfig.json", "r") as sConfig:
            config = json.loads(sConfig.read())

        self.db = NinchDB(host=config["dbHost"], user=config["dbUser"], password=config["dbPass"], database=config["dbName"])
    
    # Get most used title
    def GetMostUsedTitle(self):
        db = self.db

        # SQL Statement
        query = """
            SELECT titleID
            FROM recommendations
            GROUP BY titleID
            ORDER BY COUNT(*) DESC,        -- most occurrences first
                     SUM(playtime) DESC    -- tie-break: highest total playtime
            LIMIT 1;
        """

        # Fetch our result
        result = db.query(query)

        # Return the bitch
        if result and len(result) > 0:
            return result[0]["titleID"]
        else:
            return None
    

    def calculate_stats(self, entries):
        if not entries:
            return None

        total = len(entries)

        # Gender counts
        male_count = sum(1 for e in entries if e.get("gender") == "Male")
        female_count = sum(1 for e in entries if e.get("gender") == "Female")

        # Numeric fields
        ages = [e.get("age", 0) for e in entries]
        ratings = [e.get("ratingPercent", 0) for e in entries]
        playtimes = [e.get("playtime", 0) for e in entries]

        # Mode calculations
        appeal_mode = Counter(e.get("appeal") for e in entries).most_common(1)[0][0]
        mood_mode = Counter(e.get("mood") for e in entries).most_common(1)[0][0]
        played_with_mode = Counter(e.get("bestPlayedWhen") for e in entries).most_common(1)[0][0]

        # ---- NEW FIELDS ----
        appeal_gamers = sum(1 for e in entries if e.get("appeal") == "Gamers")
        appeal_everyone = sum(1 for e in entries if e.get("appeal") == "Everyone")

        mood_casual = sum(1 for e in entries if e.get("mood") == "Casual")
        mood_hardcore = sum(1 for e in entries if e.get("mood") == "Hardcore")

        playedwith_alone = sum(1 for e in entries if e.get("bestPlayedWhen") == "Alone")
        playedwith_friends = sum(1 for e in entries if e.get("bestPlayedWhen") == "With Friends")

        return {
            "percentageOfMaleUsers": (male_count / total) * 100,
            "percentageOfFemaleUsers": (female_count / total) * 100,
            "averageAge": sum(ages) / total,
            "averageRating": sum(ratings) / total,
            "averageAppeal": appeal_mode,
            "averageMood": mood_mode,
            "averagePlayedWith": played_with_mode,
            "averagePlaytime": sum(playtimes) / total,
            "appealGamers": appeal_gamers,
            "appealEveryone": appeal_everyone,
            "moodCasual": mood_casual,
            "moodHardcore": mood_hardcore,
            "playedwith_alone": playedwith_alone,
            "playedwith_friends": playedwith_friends
        }

# Test API
RecAPI = RecommendationsAPI()

# Get most used title
mostUsedID = RecAPI.GetMostUsedTitle()

# Get title recommendations
titleRecommendations = RecAPI.db.GetAllRecommendations()
print(RecAPI.calculate_stats(titleRecommendations))