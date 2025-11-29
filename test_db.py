from ninch_db import NinchDB

db = NinchDB(host="", user="", password="", database="")

db.AddUser("LU000000000", region="EU", language="EN", channelVersion=6)
user = db.GetUser("LU000000000")
print(user)

db.AppendSystemTitle("LU000000000", "0001000148415445")
db.AppendActivity("LU000000000", {"lastLogin": "2025-11-15 12:00:00"})
db.AppendWatchedVideo("LU000000000", {"videoName": "Test Video", "watchedAt": "2025-11-15 12:00:00"})

db.close()
