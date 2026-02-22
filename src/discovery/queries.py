from typing import List

from src.models import Platform


def build_queries(keywords: List[str], platform: Platform) -> List[str]:
    builders = {
        Platform.YOUTUBE: _youtube_queries,
        Platform.TIKTOK: _tiktok_queries,
        Platform.INSTAGRAM: _instagram_queries,
        Platform.TWITTER: _twitter_queries,
        Platform.LINKEDIN: _linkedin_queries,
    }
    return builders[platform](keywords)


def _youtube_queries(keywords: List[str]) -> List[str]:
    queries = []
    for kw in keywords:
        queries.append(f'youtube.com/@ {kw} influencer')
        queries.append(f'youtube.com/channel {kw} expert')
        queries.append(f'youtube.com/@ {kw} creator')
    return queries


def _tiktok_queries(keywords: List[str]) -> List[str]:
    queries = []
    for kw in keywords:
        queries.append(f'tiktok.com/@ {kw}')
        queries.append(f'tiktok.com/@ {kw} influencer')
    return queries


def _instagram_queries(keywords: List[str]) -> List[str]:
    queries = []
    for kw in keywords:
        queries.append(f'instagram.com {kw} influencer')
        queries.append(f'instagram.com {kw} creator')
    return queries


def _twitter_queries(keywords: List[str]) -> List[str]:
    queries = []
    for kw in keywords:
        queries.append(f'x.com {kw} influencer')
        queries.append(f'twitter.com {kw} influencer')
    return queries


def _linkedin_queries(keywords: List[str]) -> List[str]:
    queries = []
    for kw in keywords:
        queries.append(f'linkedin.com/in/ {kw}')
        queries.append(f'linkedin.com/in/ {kw} marketing')
    return queries
