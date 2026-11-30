"""Операции над бакетом S3: создание и публичный доступ."""

import json

from aiobotocore.client import AioBaseClient
from botocore.exceptions import ClientError


def build_public_read_policy(bucket: str) -> str:
    """Возвращает bucket-политику, разрешающую всем читать объекты."""
    return json.dumps(
        {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Sid": "PublicRead",
                    "Effect": "Allow",
                    "Principal": {"AWS": ["*"]},
                    "Action": ["s3:GetObject"],
                    "Resource": [f"arn:aws:s3:::{bucket}/*"],
                }
            ],
        }
    )


async def ensure_bucket(client: AioBaseClient, bucket: str) -> None:
    """Создаёт бакет, если его ещё нет."""
    try:
        await client.head_bucket(Bucket=bucket)  # type: ignore
    except ClientError as exc:
        code = exc.response.get("Error", {}).get("Code")
        if code not in {"404", "NoSuchBucket", "NotFound"}:
            raise
        await client.create_bucket(Bucket=bucket)  # type: ignore


async def ensure_public_bucket(client: AioBaseClient, bucket: str) -> None:
    """Создаёт бакет при отсутствии и включает публичное чтение."""
    await ensure_bucket(client, bucket)
    await client.put_bucket_policy(  # type: ignore
        Bucket=bucket,
        Policy=build_public_read_policy(bucket),
    )
