"""Exercise only emulated S3 requests. Deny outbound sockets during the test."""

import socket
from pathlib import Path

import pytest


def test_private_archive(monkeypatch):
    moto = pytest.importorskip("moto")
    import boto3
    import yaml

    def offline(*args, **kwargs):
        raise AssertionError("Network access is disabled in the S3 test")

    monkeypatch.setattr(socket.socket, "connect", offline)
    monkeypatch.setenv("AWS_EC2_METADATA_DISABLED", "true")
    root = Path(__file__).resolve().parents[1]
    template = (root / "infra/demo-bucket.yaml").read_text()
    config = yaml.safe_load(template.split("Outputs:")[0])["Resources"]["DemoBucket"][
        "Properties"
    ]
    block = config["PublicAccessBlockConfiguration"]
    assert all(
        block[k]
        for k in [
            "BlockPublicAcls",
            "BlockPublicPolicy",
            "IgnorePublicAcls",
            "RestrictPublicBuckets",
        ]
    )
    bucket = "deallens-offline-test"
    key = "artifacts/DealLens.html"
    with moto.mock_aws():
        s3 = boto3.client(
            "s3",
            region_name="us-east-1",
            aws_access_key_id="testing",
            aws_secret_access_key="testing",
        )
        s3.create_bucket(Bucket=bucket)
        s3.put_public_access_block(Bucket=bucket, PublicAccessBlockConfiguration=block)
        s3.put_bucket_versioning(
            Bucket=bucket, VersioningConfiguration=config["VersioningConfiguration"]
        )
        s3.put_bucket_encryption(
            Bucket=bucket,
            ServerSideEncryptionConfiguration={
                "Rules": [
                    {
                        "ApplyServerSideEncryptionByDefault": rule[
                            "ServerSideEncryptionByDefault"
                        ]
                    }
                    for rule in config["BucketEncryption"][
                        "ServerSideEncryptionConfiguration"
                    ]
                ]
            },
        )
        assert (
            s3.get_public_access_block(Bucket=bucket)["PublicAccessBlockConfiguration"]
            == block
        )
        assert (
            s3.get_bucket_encryption(Bucket=bucket)[
                "ServerSideEncryptionConfiguration"
            ]["Rules"][0]["ApplyServerSideEncryptionByDefault"]["SSEAlgorithm"]
            == "AES256"
        )
        content = (root / "DealLens.html").read_bytes()
        v1 = s3.put_object(Bucket=bucket, Key=key, Body=content)["VersionId"]
        v2 = s3.put_object(Bucket=bucket, Key=key, Body=b"updated")["VersionId"]
        assert v1 != v2
        assert (
            s3.get_object(Bucket=bucket, Key=key, VersionId=v1)["Body"].read()
            == content
        )
