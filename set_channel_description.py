"""
Set the Velocity Korean Podcast YouTube channel description (About section).
"""
import os, json
from pathlib import Path
from dotenv import load_dotenv
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

load_dotenv()

CHANNEL_DESCRIPTION = "🎙️ Velocity Korean Podcast - 한국어를 자연스럽게 배워 보세요\n\n🌐 Official Website: https://velocitykorean.com/\n📖 Free Study Guides: https://velocitykorean.com/blog/\n\n매일 업데이트되는 이중 언어 한국어 팟캐스트. Mina와 Joon의 A2 레벨 대화로 한국어를 자연스럽게 배워 보세요. 모든 한국어에는 로마자 표기(romaja)와 영어 번역이 포함됩니다.\n\nDaily bilingual Korean podcast with romaja transliteration. Simple A2-level conversations between Mina and Joon. Every Korean line includes romaja and English translation.\n\n📚 WHAT YOU'LL GET:\n• Daily bilingual conversations (Korean + English + Romaja)\n• Natural pronunciation from native speakers\n• Practical vocabulary for everyday life\n• Free companion guides at velocitykorean.com\n\n🇰🇷 How to use this podcast:\n1. Listen to the Korean, try to understand\n2. Read the romaja transliteration\n3. Check the English translation\n4. Repeat the phrases out loud\n\n🔔 Subscribe for daily lessons.\n\n📅 New episodes every day!\n\n#LearnKorean #KoreanPodcast #Bilingual #LanguageLearning #VelocityKorean"


def _get_creds():
    cid = os.getenv("YT_CLIENT_ID")
    csecret = os.getenv("YT_CLIENT_SECRET")
    refresh = os.getenv("YT_REFRESH_TOKEN")
    if cid and csecret and refresh:
        return Credentials(None, refresh_token=refresh,
                           token_uri="https://oauth2.googleapis.com/token",
                           client_id=cid, client_secret=csecret)
    tok_file = Path(__file__).parent / "token.json"
    candidates = [
        tok_file,
        Path(r'C:\Users\kreg9\Downloads\kreggscode\open code\bots\youtube refresh tokens bot\token_Velocity Korean podcast.json'),
    ]
    for c in candidates:
        if c.exists():
            tok = json.load(open(c, encoding='utf-8'))
            return Credentials(None, refresh_token=tok['refresh_token'],
                               token_uri="https://oauth2.googleapis.com/token",
                               client_id=tok['client_id'], client_secret=tok['client_secret'])
    raise ValueError("No YouTube credentials found")


def main():
    creds = _get_creds()
    creds.refresh(Request())
    service = build("youtube", "v3", credentials=creds)
    channels = service.channels().list(part="brandingSettings", mine=True).execute()
    channel_id = channels["items"][0]["id"]
    branding = dict(channels["items"][0]["brandingSettings"])
    branding.setdefault("channel", {})
    branding["channel"]["description"] = CHANNEL_DESCRIPTION
    body = {"id": channel_id, "brandingSettings": branding}
    resp = service.channels().update(part="brandingSettings", body=body).execute()
    new_desc = resp["brandingSettings"]["channel"].get("description", "")
    print("Channel:", channel_id)
    print("Description set to", len(new_desc), "chars")


if __name__ == "__main__":
    main()
