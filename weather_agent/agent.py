import os
import httpx
from dotenv import load_dotenv

from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm


load_dotenv()

MODEL_NAME = os.getenv("MODEL_NAME")
GEO_URL = os.getenv("GEO_URL")
WEATHER_URL = os.getenv("WEATHER_URL")
WEATHER_API_KEY = os.getenv("WEATHER_API_KEY")

WEATHER_NOW = '/now'
WEATHER_HOURS_24 = '/24h'
WEATHER_HOURS_72 = '/72h'
WEATHER_HOURS_168 = '/168h'
WEATHER_DAYS_3 = '/3d'
WEATHER_DAYS_7 = '/7d'
WEATHER_DAYS_10 = '/10d'
WEATHER_DAYS_15 = '/15d'
WEATHER_DAYS_30 = '/30d'


def get_headers() -> dict:
    return {
        "X-QW-Api-Key": WEATHER_API_KEY
    }


async def get_location_id(city: str):
    params = {
        "location": city
    }
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(GEO_URL, headers=get_headers(), params=params)
        r.raise_for_status()
        data = r.json()
        return data
    return None


async def get_current_weather(city: str) -> dict:
    """
    获取当前天气
    :param city: 城市的中文名
    :return: 天气信息
    """
    data = await get_location_id(city)
    if data is None:
        return {
            "status": "error",
            "message": "检索城市信息失败"
        }

    location_id = data["location"][0]["id"]
    params = {
        "location": location_id
    }
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(WEATHER_URL+WEATHER_NOW, headers=get_headers(), params=params)
        r.raise_for_status()
        data = r.json()

    # Extract a concise summary
    weather_main = data["now"]["text"]
    temp = data["now"]["temp"]
    feels_like = data["now"]["feelsLike"]
    humidity = data["now"]["humidity"]
    return {
        "status": "success",
        "city": city,
        "weather": weather_main,
        "temp": f"{temp}°C",
        "feels_like": f"{feels_like}°C",
        "humidity": f"{humidity}%",
    }


async def get_hourly_forecast (city: str, hours: int) -> dict:
    """
    获取后续n小时后的天气，n的取值范围在1到168小时之间
    :param city: 城市的中文名
    :param hours: 小时数
    :return: 天气信息
    """
    data = await get_location_id(city)
    if data is None:
        return {
            "status": "error",
            "message": "检索城市信息失败"
        }
    
    search_hours = None
    if hours <= 24:
        search_hours = WEATHER_HOURS_24
    elif hours <= 72:
        search_hours = WEATHER_HOURS_72
    elif hours <= 168:
        search_hours = WEATHER_HOURS_168
    else:
        return {
            "status": "error",
            "message": "查询的小时数过长，请换算成天数再调用'get_daily_forecast'进行查询"
        }


    location_id = data["location"][0]["id"]
    params = {
        "location": location_id
    }
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(WEATHER_URL+search_hours, headers=get_headers(), params=params)
        r.raise_for_status()
        data = r.json()
    search_information = data["hourly"][hours-1]

    # Extract a concise summary
    weather_main = search_information["text"]
    temp = search_information["temp"]
    humidity = search_information["humidity"]
    return {
        "status": "success",
        "city": city,
        "weather": weather_main,
        "temp": f"{temp}°C",
        "humidity": f"{humidity}%",
    }


async def get_daily_forecast (city: str, days: int) -> dict:
    """
    获取后续n天的天气，n的取值范围在1到30天之间
    :param city: 城市的中文名
    :param days: 天数
    :return: 天气信息
    """
    data = await get_location_id(city)
    if data is None:
        return {
            "status": "error",
            "message": "检索城市信息失败"
        }
    
    search_days = None
    if days <= 3:
        search_days = WEATHER_DAYS_3
    elif days <= 7:
        search_days = WEATHER_DAYS_7
    elif days <= 10:
        search_days = WEATHER_DAYS_10
    elif days <= 15:
        search_days = WEATHER_DAYS_15
    elif days <= 30:
        search_days = WEATHER_DAYS_30
    else:
        return {
            "status": "error",
            "message": "暂不支持超过30天的天气预测"
        }


    location_id = data["location"][0]["id"]
    params = {
        "location": location_id
    }
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(WEATHER_URL+search_days, headers=get_headers(), params=params)
        r.raise_for_status()
        data = r.json()
    print('-'*90)
    print(data)
    print('-'*90)
    search_information = data["daily"][days-1]

    # Extract a concise summary
    weather_day = search_information["textDay"]
    weather_night = search_information["textNight"]
    tempMax = search_information["tempMax"]
    tempMin = search_information["tempMin"]
    humidity = search_information["humidity"]
    return {
        "status": "success",
        "city": city,
        "weather_day": weather_day,
        "weather_night": weather_night,
        "tempMax": f"{tempMax}°C",
        "tempMin": f"{tempMin}°C",
        "humidity": f"{humidity}%",
    }


root_agent = Agent(
    model=LiteLlm(model=MODEL_NAME),
    name='weather_agent',
    description="提供天气相关查询，如果查询的小时数超过168，则自动换算成天数进行查询",
    instruction="You are a helpful assistant that tells the weather information of the city. Use the 'get_current_weather', 'get_hourly_forecast', 'get_daily_forecast' tools for this purpose.",
    tools=[get_current_weather, get_hourly_forecast, get_daily_forecast]
)
