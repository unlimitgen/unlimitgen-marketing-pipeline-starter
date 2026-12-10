#!/usr/bin/env python3
"""Offline marketing batch pipeline planner and payload builder for UnlimitGen.

Plans multi-modal content waves (text, images, speech, short video) while
strictly respecting Creator / Pro / Business hourly quotas, 30-day video credit
budgets, and parallelism caps (5 / 15 / 25). Makes zero network calls.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
import math
import sys
from typing import Any
import uuid

API_BASE_URL = "https://api.unlimitgen.com/v1"

PIPELINE_MODELS = {
    "text": "claude-sonnet-5-5",
    "image": "nano-banana-3",
    "speech": "eleven_v4",
    "video": "gemini-omni-1.2-flash",
}


@dataclass(frozen=True)
class PlanLimits:
    plan_id: str
    name: str
    price_rub: int
    period_days: int
    images_per_hour: int
    speech_chars_per_hour: int
    transcription_minutes_per_hour: int
    text_tokens_per_hour: int
    video_credits_per_period: int
    parallelism: int


PLANS: dict[str, PlanLimits] = {
    "creator": PlanLimits(
        plan_id="creator",
        name="Creator",
        price_rub=2990,
        period_days=30,
        images_per_hour=125,
        speech_chars_per_hour=200_000,
        transcription_minutes_per_hour=30,
        text_tokens_per_hour=200_000,
        video_credits_per_period=60,
        parallelism=5,
    ),
    "pro": PlanLimits(
        plan_id="pro",
        name="Pro",
        price_rub=4990,
        period_days=30,
        images_per_hour=500,
        speech_chars_per_hour=500_000,
        transcription_minutes_per_hour=60,
        text_tokens_per_hour=500_000,
        video_credits_per_period=150,
        parallelism=15,
    ),
    "business": PlanLimits(
        plan_id="business",
        name="Business",
        price_rub=12000,
        period_days=30,
        images_per_hour=1000,
        speech_chars_per_hour=1_000_000,
        transcription_minutes_per_hour=240,
        text_tokens_per_hour=2_000_000,
        video_credits_per_period=600,
        parallelism=25,
    ),
}


@dataclass(frozen=True)
class CampaignPreset:
    preset_id: str
    title: str
    description: str
    text_requests: int
    tokens_per_text_request: int
    images: int
    speech_clips: int
    chars_per_speech_clip: int
    video_clips: int
    guide_urls: tuple[str, ...]


PRESETS: dict[str, CampaignPreset] = {
    "marketplace-cards": CampaignPreset(
        preset_id="marketplace-cards",
        title="Карточки товаров WB и Ozon (10 SKU × 5 слайдов)",
        description="Офферы, тезисы для инфографики и фоны под 5 слайдов на каждый товар.",
        text_requests=20,
        tokens_per_text_request=2500,
        images=50,
        speech_clips=0,
        chars_per_speech_clip=0,
        video_clips=0,
        guide_urls=(
            "https://unlimitgen.com/blog/neyroseti-dlya-kartochek-wb-ozon",
            "https://unlimitgen.com/blog/infografika-dlya-kartochki-tovara-5-slaydov",
        ),
    ),
    "reels-campaign": CampaignPreset(
        preset_id="reels-campaign",
        title="Кампания Reels / Shorts (15 роликов)",
        description="Сценарии, обложки в Nano Banana 3, озвучка ElevenLabs v4 и короткие 720p-клипы.",
        text_requests=15,
        tokens_per_text_request=2000,
        images=30,
        speech_clips=15,
        chars_per_speech_clip=900,
        video_clips=15,
        guide_urls=(
            "https://unlimitgen.com/blog/ai-ozvuchka-dlya-reels-shorts-i-reklamy",
            "https://unlimitgen.com/blog/ai-video-dlya-smm-i-reklamy",
        ),
    ),
    "smm-monthly-pack": CampaignPreset(
        preset_id="smm-monthly-pack",
        title="Контент-пакет SMM на месяц (посты + креативы + ролики)",
        description="Месячный контент-план, рекламные гипотезы, озвучка и серия коротких роликов.",
        text_requests=40,
        tokens_per_text_request=3000,
        images=120,
        speech_clips=20,
        chars_per_speech_clip=1200,
        video_clips=20,
        guide_urls=(
            "https://unlimitgen.com/blog/kontent-na-mesyac-za-2-chasa-v-nedelyu",
            "https://unlimitgen.com/blog/ai-kreativy-dlya-targeta-i-reklamy",
            "https://unlimitgen.com/blog/kontent-plan-i-avtomatizaciya-smm-cherez-mcp",
        ),
    ),
}


def _waves_needed(total: int, per_hour_limit: int) -> int:
    if total <= 0:
        return 0
    return math.ceil(total / per_hour_limit)


def _chunk_concurrency(items_count: int, parallelism: int) -> int:
    if items_count <= 0:
        return 0
    return min(items_count, parallelism)


def build_sample_payloads(preset: CampaignPreset) -> list[dict[str, Any]]:
    """Build representative UnlimitGen HTTP API payloads with fresh Idempotency-Keys."""
    payloads: list[dict[str, Any]] = [
        {
            "stage": "text",
            "method": "POST",
            "url": f"{API_BASE_URL}/chat/completions",
            "headers": {
                "Authorization": "Bearer $UNLIMITGEN_API_KEY",
                "Idempotency-Key": str(uuid.uuid4()),
                "Content-Type": "application/json",
            },
            "body": {
                "model": PIPELINE_MODELS["text"],
                "messages": [
                    {
                        "role": "user",
                        "content": f"Подготовь структуру контента для сценария: {preset.title}.",
                    }
                ],
                "max_tokens": 800,
            },
        },
        {
            "stage": "image",
            "method": "POST",
            "url": f"{API_BASE_URL}/images/generations",
            "headers": {
                "Authorization": "Bearer $UNLIMITGEN_API_KEY",
                "Idempotency-Key": str(uuid.uuid4()),
                "Content-Type": "application/json",
            },
            "body": {
                "model": PIPELINE_MODELS["image"],
                "prompt": "Чистая коммерческая композиция товара в мягком студийном свете, пространство под типографику.",
                "size": "1024x1024",
            },
        },
    ]
    if preset.speech_clips > 0:
        payloads.append(
            {
                "stage": "speech",
                "method": "POST",
                "url": f"{API_BASE_URL}/audio/speech",
                "headers": {
                    "Authorization": "Bearer $UNLIMITGEN_API_KEY",
                    "Idempotency-Key": str(uuid.uuid4()),
                    "Content-Type": "application/json",
                },
                "body": {
                    "model": PIPELINE_MODELS["speech"],
                    "input": "Три детали, которые повышают конверсию карточки товара уже на первом экране.",
                },
            }
        )
    if preset.video_clips > 0:
        payloads.append(
            {
                "stage": "video",
                "method": "POST",
                "url": f"{API_BASE_URL}/videos/generations",
                "headers": {
                    "Authorization": "Bearer $UNLIMITGEN_API_KEY",
                    "Idempotency-Key": str(uuid.uuid4()),
                    "Content-Type": "application/json",
                },
                "body": {
                    "model": PIPELINE_MODELS["video"],
                    "prompt": "Плавный проезд камеры вокруг продукта на тёплом матовом фоне, мягкий контровой свет.",
                    "duration_seconds": 4,
                    "resolution": "720p",
                    "aspect_ratio": "9:16",
                    "audio": False,
                },
            }
        )
    return payloads


def plan_campaign(plan_id: str, preset_id: str, scale: int = 1) -> dict[str, Any]:
    if plan_id not in PLANS:
        raise ValueError(f"Unknown plan: {plan_id}")
    if preset_id not in PRESETS:
        raise ValueError(f"Unknown preset: {preset_id}")
    if scale < 1:
        raise ValueError("Scale must be >= 1")

    plan = PLANS[plan_id]
    preset = PRESETS[preset_id]

    total_text_requests = preset.text_requests * scale
    total_text_tokens = total_text_requests * preset.tokens_per_text_request
    total_images = preset.images * scale
    total_speech_clips = preset.speech_clips * scale
    total_speech_chars = total_speech_clips * preset.chars_per_speech_clip
    total_video_clips = preset.video_clips * scale

    hourly_waves = {
        "text": _waves_needed(total_text_tokens, plan.text_tokens_per_hour),
        "image": _waves_needed(total_images, plan.images_per_hour),
        "speech": _waves_needed(total_speech_chars, plan.speech_chars_per_hour),
    }
    recommended_hours = max(1, *hourly_waves.values())
    video_fits_period = total_video_clips <= plan.video_credits_per_period

    stage_concurrency = {
        "text": _chunk_concurrency(total_text_requests, plan.parallelism),
        "image": _chunk_concurrency(total_images, plan.parallelism),
        "speech": _chunk_concurrency(total_speech_clips, plan.parallelism),
        "video": _chunk_concurrency(total_video_clips, plan.parallelism),
    }

    return {
        "plan": asdict(plan),
        "preset": {
            "id": preset.preset_id,
            "title": preset.title,
            "description": preset.description,
            "scale": scale,
            "guide_urls": list(preset.guide_urls),
        },
        "models": dict(PIPELINE_MODELS),
        "totals": {
            "text_requests": total_text_requests,
            "text_tokens": total_text_tokens,
            "images": total_images,
            "speech_clips": total_speech_clips,
            "speech_chars": total_speech_chars,
            "video_clips": total_video_clips,
        },
        "scheduling": {
            "max_parallel_requests": plan.parallelism,
            "stage_batch_concurrency": stage_concurrency,
            "hourly_waves_by_stage": hourly_waves,
            "recommended_hours": recommended_hours,
            "video_credits_limit_30d": plan.video_credits_per_period,
            "video_fits_30d_period": video_fits_period,
        },
        "sample_payloads": build_sample_payloads(preset),
    }


def run_offline_self_check(args: argparse.Namespace) -> dict[str, Any]:
    primary_plan = plan_campaign(args.plan, args.preset, scale=args.scale)
    plan_matrix = {
        pid: {
            "parallelism": PLANS[pid].parallelism,
            "recommended_hours": plan_campaign(pid, args.preset, scale=args.scale)["scheduling"][
                "recommended_hours"
            ],
            "video_fits_30d_period": plan_campaign(pid, args.preset, scale=args.scale)[
                "scheduling"
            ]["video_fits_30d_period"],
        }
        for pid in ("creator", "pro", "business")
    }

    invariants_ok = (
        PLANS["creator"].parallelism == 5
        and PLANS["pro"].parallelism == 15
        and PLANS["business"].parallelism == 25
        and all(
            c <= primary_plan["plan"]["parallelism"]
            for c in primary_plan["scheduling"]["stage_batch_concurrency"].values()
        )
        and len(primary_plan["sample_payloads"]) >= 2
        and all(
            p["url"].startswith(API_BASE_URL)
            for p in primary_plan["sample_payloads"]
        )
    )

    return {
        "ok": invariants_ok,
        "mode": "dry-run",
        "network_calls": 0,
        "api_base_url": API_BASE_URL,
        "pricing_url": "https://unlimitgen.com/pricing",
        "docs_url": "https://unlimitgen.com/docs/api",
        "plan_comparison": plan_matrix,
        "campaign_plan": primary_plan,
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="UnlimitGen marketing batch pipeline planner (offline --dry-run)."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=True,
        help="Run offline schedule and payload verification (0 network calls, default).",
    )
    parser.add_argument("--plan", choices=tuple(PLANS.keys()), default="pro")
    parser.add_argument("--preset", choices=tuple(PRESETS.keys()), default="reels-campaign")
    parser.add_argument("--scale", type=int, default=1)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    report = run_offline_self_check(args)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
