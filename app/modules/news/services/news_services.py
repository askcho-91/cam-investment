import asyncio
import enum
from os import getenv
import httpx
from app.core.dependencies import redis_dependency
import json
from logging import getLogger
from datetime import datetime, timedelta

logger = getLogger(__name__)
NG_STOCK_API_URL = getenv("NG_STOCK_API_URL")
FINNHUB_API_URL = getenv("FINNHUB_API_URL")
FINNHUB_API_KEY = getenv("FINNHUB_API_KEY")


WORLD_NEWS_API_URL = getenv("WORLD_NEWS_API_URL")
WORLD_NEWS_API_KEY = getenv("WORLD_NEWS_API_KEY")


class CategoryEnum(str, enum.Enum):
    merger = "merger"
    general = "general"
    forex = "forex"
    crypto = "crypto"


class NGXCategoryEnum(str, enum.Enum):
    business = "business"
    science = "science"
    technology = "technology"
    education = "education"
    health = "health"
    environment = "environment"


async def get_global_news(
    redis: redis_dependency, category: CategoryEnum
) -> list[dict]:
    async with httpx.AsyncClient() as client:
        try:
            result = await redis.get(f"finnhub_news_data:{category.value}")
            if result:
                return json.loads(result)

            response = await client.get(
                f"{FINNHUB_API_URL}/news?category={category.value}&token={FINNHUB_API_KEY}"
            )
            response.raise_for_status()
            raw_data = response.json()

            result = []
            for item in raw_data:
                publised_at = datetime.fromtimestamp(float(item.get("datetime")))
                if publised_at < datetime.now() - timedelta(days=30):
                    continue
                result.append(
                    {
                        "headline": item.get("headline"),
                        "image": item.get("image"),
                        "url": item.get("url"),
                        "categories": [item.get("category")],
                        "published_at": publised_at.isoformat(),
                        "summary": item.get("summary"),
                    }
                )

            await redis.setex(
                f"finnhub_news_data:{category.value}", 60 * 30, json.dumps(result)
            )
            return result
        except httpx.HTTPStatusError as e:
            return {
                "error": f"HTTP error occurred: {e.response.status_code} - {e.response.text}"
            }
        except httpx.RequestError as e:
            return {"error": f"Request error occurred: {str(e)}"}


async def get_ngn_news(
    redis: redis_dependency, category: NGXCategoryEnum = NGXCategoryEnum.business
) -> list[dict]:

    result = await redis.get("ngn_news:" + category.value)
    if result:
        print("Returning cached NGN news data")
        return json.loads(result)

    async with httpx.AsyncClient() as client:
        headers = {"x-api-key": WORLD_NEWS_API_KEY}
        query_params = {
            "source-country": "ng",
            "categories": f"{category.value}",
            "number": 50,
        }

        logger.info(f"Fetching NGX movers data from API...{headers} {query_params}")
        try:

            response = await client.get(
                f"{WORLD_NEWS_API_URL}/search-news",
                headers=headers,
                params=query_params,
            )
            response.raise_for_status()
            print(response.url)
        except httpx.HTTPStatusError as e:
            logger.error(
                f"HTTP error occurred while fetching NGX news data: {e.response.status_code} - {e.response.text}"
            )
            return {
                "error": f"HTTP error occurred while fetching NGX news data: {e.response.status_code} - {e.response.text}"
            }
        raw_data = response.json().get("news", [])
        # change cover-image to image and title to healine
        print(raw_data)

        result = []
        for item in raw_data:
            result.append(
                {
                    "headline": item.get("title"),
                    "image": item.get("image"),
                    "url": item.get("url"),
                    "summary": item.get("summary"),
                    "published_at": item.get("publish_date"),
                    "categories": [item.get("category")],
                }
            )

        await redis.setex("ngn_news:" + category.value, 60 * 60 * 2, json.dumps(result))
        return result
