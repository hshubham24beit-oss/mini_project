# news/utils.py (debug version)
import requests
from .models import Article, Category

def fetch_latest_news_debug():
    # Paste your key here (exactly as shown on newsapi profile)
    API_KEY = "b498f69c67d74e1f854902bdfaf2665a"  # <- replace if you want; already set as you showed

    # build a few test URLs we'll try (one for top-headlines, one for everything)
    urls = {
        "top_headlines_country": f"https://newsapi.org/v2/top-headlines?country=in&pageSize=5&apiKey={API_KEY}",
        "top_headlines_general": f"https://newsapi.org/v2/top-headlines?pageSize=5&apiKey={API_KEY}",
        "everything_tech": f"https://newsapi.org/v2/everything?q=technology&pageSize=5&apiKey={API_KEY}",
    }

    print("Using API KEY (first 8 chars):", API_KEY[:8], " (length:", len(API_KEY), ")")
    for name, url in urls.items():
        print("\n--- Requesting:", name)
        print("URL:", url)
        try:
            r = requests.get(url, timeout=15)
        except Exception as e:
            print("Request failed with exception:", repr(e))
            continue

        print("Status code:", r.status_code)
        try:
            j = r.json()
        except Exception as e:
            print("Failed to parse JSON:", repr(e))
            print("Raw text:", r.text[:1000])
            continue

        print("Top-level keys:", list(j.keys()))
        # print full JSON safely but truncated
        import json
        pretty = json.dumps(j, indent=2) 
        print("JSON preview (first 2000 chars):\n", pretty[:2000])

        # if articles exist, show short summary
        if j.get("status") == "ok" and j.get("articles"):
            print("Found", len(j.get("articles")), "articles; sample titles:")
            for a in j.get("articles")[:5]:
                print(" -", (a.get("title") or "")[:120])
        else:
            print("No articles or non-ok status. message/code:", j.get("message"), j.get("code"))

    # optionally attempt to store one (for later) - commented out for pure debugging
    # if you want DB test, uncomment below.
    # try:
    #     if j.get("status") == "ok" and j.get("articles"):
    #         item = j["articles"][0]
    #         cat, _ = Category.objects.get_or_create(name=item.get("source",{}).get("name","General"))
    #         Article.objects.create(title=item.get("title") or "No title", content=item.get("description") or "", image_url=item.get("urlToImage") or "", category=cat)
    #         print("Saved one article to DB")
    # except Exception as e:
    #     print("DB save attempt failed:", e)

    print("\nDebug fetch complete.")
