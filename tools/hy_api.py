import base64
import datetime
import hashlib
import hmac
import json
import os
import sys
import time
import urllib.request

HOST = "ai3d.tencentcloudapi.com"
VERSION = "2025-05-13"
JOBS = {"texture": ("SubmitTextureTo3DJob", "DescribeTextureTo3DJob"),
        "rig": ("SubmitAutoRiggingJob", "DescribeAutoRiggingJob")}


def call(action, payload):
    body = json.dumps(payload)
    timestamp = int(time.time())
    date = datetime.datetime.fromtimestamp(timestamp, datetime.timezone.utc).strftime("%Y-%m-%d")
    content_type = "application/json; charset=utf-8"
    signed = "content-type;host;x-tc-action"
    canonical = "\n".join(["POST", "/", "", f"content-type:{content_type}\nhost:{HOST}\nx-tc-action:{action.lower()}\n",
                           signed, hashlib.sha256(body.encode()).hexdigest()])
    scope = f"{date}/ai3d/tc3_request"
    to_sign = "\n".join(["TC3-HMAC-SHA256", str(timestamp), scope, hashlib.sha256(canonical.encode()).hexdigest()])

    def digest(key, value):
        return hmac.new(key, value.encode(), hashlib.sha256).digest()

    secret = digest(digest(digest(("TC3" + os.environ["TENCENT_SECRET_KEY"]).encode(), date), "ai3d"), "tc3_request")
    signature = hmac.new(secret, to_sign.encode(), hashlib.sha256).hexdigest()
    request = urllib.request.Request(f"https://{HOST}/", data=body.encode(), headers={
        "Authorization": f"TC3-HMAC-SHA256 Credential={os.environ['TENCENT_SECRET_ID']}/{scope}, SignedHeaders={signed}, Signature={signature}",
        "Content-Type": content_type, "Host": HOST, "X-TC-Action": action, "X-TC-Version": VERSION,
        "X-TC-Timestamp": str(timestamp), "X-TC-Region": "ap-guangzhou"})
    with urllib.request.urlopen(request, timeout=180) as response:
        return json.load(response)["Response"]


def describe(kind, job_id):
    return call(JOBS[kind][1], {"JobId": job_id})


def wait(kind, job_id):
    for _ in range(180):
        result = describe(kind, job_id)
        if result.get("Status") in ("DONE", "FAIL"):
            return result
        time.sleep(5)
    return result


def main():
    command, kind = sys.argv[1], sys.argv[2]
    if command == "submit":
        payload = {"File3D": {"Type": "GLB", "Url": sys.argv[3]}}
        if kind == "texture":
            payload.update({"Image": {"Base64": base64.b64encode(open(sys.argv[4], "rb").read()).decode()},
                            "EnablePBR": True, "TextureSize": 2048, "EnableKeepUV": False})
        result = call(JOBS[kind][0], payload)
    elif command == "describe":
        result = describe(kind, sys.argv[3])
    else:
        result = wait(kind, sys.argv[3])
    print(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
