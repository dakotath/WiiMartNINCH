# videoDownloader.py
# (C)2025 Dakota Thorpe
# Uses YouTube API to get Nintendo's most recent videos, then ytp-dlp them.
import os
import requests
from PIL import Image
from io import BytesIO
from yt_dlp import YoutubeDL

# Static Keys
YOUTUBE_API_KEY = "YOUR_API_KEY"

# Static ID's
NoA_CID = "UCGIY_O-8vW4rfX98KlMkvRg"

# Get 10 most recent videos
def GetMostRecent(channelID, maxResults):
    """
    Fetches JSON from the specified URL and returns a list of dictionaries with
    videoID, lowQualityThumbnailURL, and videoName for each video item.
    """
    url = f"https://www.googleapis.com/youtube/v3/search?key={YOUTUBE_API_KEY}&channelId={channelID}&part=snippet,id&order=date&maxResults={maxResults}&type=video"
    try:
        response = requests.get(url)
        response.raise_for_status()  # Raises HTTPError for bad responses
        data = response.json()
        
        results = []
        for item in data.get("items", []):
            # Make sure this item is a video
            if item.get("id", {}).get("kind") == "youtube#video":
                video_info = {
                    "videoID": item["id"]["videoId"],
                    "lowQualityThumbnailURL": item["snippet"]["thumbnails"]["default"]["url"],
                    "videoName": item["snippet"]["title"]
                }
                results.append(video_info)
        return results

    except requests.exceptions.RequestException as e:
        print(f"Error fetching data: {e}")
        return []
    except ValueError as e:
        print(f"Error parsing JSON: {e}")
        return []

# Video downloader
def download_video(video_url, video_id, channel_id):
    """
    Downloads a YouTube video using yt-dlp.
    Saves it as dlVideos/<videoID>_<channelID>.mp4
    """
    # Ensure the download folder exists
    os.makedirs("dlVideos", exist_ok=True)
    
    # Construct the output template
    output_template = os.path.join("dlVideos", f"{video_id}_{channel_id}.mp4")
    
    ydl_opts = {
        "format": "mp4",  # Download in mp4 format
        "outtmpl": output_template,  # Output file name template
        "noplaylist": True  # Ensure only single video downloads
    }
    
    with YoutubeDL(ydl_opts) as ydl:
        ydl.download([video_url])

# Download and resize thumbnail
def download_thumbnail(thumbnail_url, video_id, channel_id):
    """
    Downloads a thumbnail image from a URL, resizes it to 96x72,
    and saves it as dlThumbs/<videoID>_<channelID>.jpg
    """
    # Ensure the download folder exists
    os.makedirs("dlThumbs", exist_ok=True)
    
    try:
        # Download the image
        response = requests.get(thumbnail_url)
        response.raise_for_status()
        
        # Open the image and resize
        img = Image.open(BytesIO(response.content))
        img = img.resize((96, 72), Image.ANTIALIAS)
        
        # Save the resized image
        output_path = os.path.join("dlThumbs", f"{video_id}_{channel_id}.jpg")
        img.save(output_path, format="JPEG")
        
        print(f"Thumbnail saved to {output_path}")
    except requests.exceptions.RequestException as e:
        print(f"Error downloading thumbnail: {e}")
    except Exception as e:
        print(f"Error processing image: {e}")

# Test API
results = GetMostRecent(NoA_CID, 10)
for result in results:
    videoName = f"{result['videoID']}_{NoA_CID}.mp4"
    videoURL = f"https://youtube.com/watch?v={result['videoID']}"
    print(f"Downloading video and thumbnail for {videoName}")
    download_video(videoURL, result["videoID"], NoA_CID)
    download_thumbnail(result["lowQualityThumbnailURL"], result["videoID"], NoA_CID)