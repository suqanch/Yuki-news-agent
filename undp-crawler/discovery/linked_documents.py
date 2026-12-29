"""复核已验证报道链接的公开政策附件。"""
import argparse
import subprocess
from time import sleep
from urllib.robotparser import RobotFileParser
from pathlib import Path
from urllib.parse import urlsplit

from discovery.survey import SurveyAccess
from storage.files import atomic_write,calculate_sha256,read_json,write_json

APPROVED={"economist":{"regultek.gov.kg","www.tamchysfit.kg"},
          "news24":{"www.confidencegroup.ru"}}


def system_get(url):
    result=subprocess.run(["/usr/bin/curl","-q","-sS","--max-time","20","-A",
                           "UNDP-News-POC/1.0","-w","\n%{http_code}",url],
                          capture_output=True,check=True)
    content,status=result.stdout.rsplit(b"\n",1)
    return int(status),content


def system_rules(host):
    status,body=system_get(f"https://{host}/robots.txt")
    if status not in (200,404,410) or (status==200 and body.lstrip().startswith(b"<")):
        raise ValueError(f"system trust robots status {status}")
    rules=RobotFileParser()
    rules.parse(body.decode("utf-8").splitlines() if status==200 else [])
    return rules


def run(folder:Path,system_trust=False):
    counts={}
    rules=system_rules("regultek.gov.kg") if system_trust else None
    for sid,hosts in APPROVED.items():
        with SurveyAccess(sorted(hosts)) as access:
            cache={}
            for path in sorted((folder/"articles").glob(f"{sid}-*.json")):
                article=read_json(path,{})
                changed=False
                for index,attachment in enumerate(article["attachments"]):
                    url=attachment["url"]
                    if urlsplit(url).hostname not in hosts or attachment["status"]=="downloaded":
                        continue
                    if url not in cache:
                        try:
                            if rules is not None and urlsplit(url).netloc=="regultek.gov.kg" and urlsplit(url).scheme=="https":
                                if not rules.can_fetch("UNDP-News-POC",url):
                                    raise PermissionError("robots disallow")
                                sleep(max(1.2,rules.crawl_delay("UNDP-News-POC") or 0))
                                status,content=system_get(url)
                            else:
                                response=access.get(url)
                                status,content=response.status_code,response.content
                            if status!=200 or not content.startswith(b"%PDF-"):
                                raise ValueError(f"HTTP {status} or invalid PDF")
                            file=folder/"attachments"/(calculate_sha256(url.encode())+".pdf")
                            atomic_write(file,content)
                            cache[url]=dict(url=url,status="downloaded",file=str(file.relative_to(folder)),
                                            sha256=calculate_sha256(content))
                        except Exception as error:
                            cache[url]=dict(url=url,status="failed",error=str(error)[:160] or type(error).__name__)
                    article["attachments"][index]=cache[url]
                    changed=True
                if changed:
                    write_json(path,article)
            all_links={}
            for path in sorted((folder/"articles").glob(f"{sid}-*.json")):
                for attachment in read_json(path,{})["attachments"]:
                    if urlsplit(attachment["url"]).hostname in hosts:
                        all_links[attachment["url"]]=attachment
            counts[sid]=list(all_links.values())
    write_json(folder/"linked_documents.json",counts)
    return counts


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--folder",required=True,type=Path)
    parser.add_argument("--system-trust",action="store_true")
    args=parser.parse_args()
    print(run(args.folder,args.system_trust))
