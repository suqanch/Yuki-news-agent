from config import URLS
from models import CollectionContext


def collect(ctx: CollectionContext) -> None:
    """只检查入口，若 robots 限制访问则由网络层停止。"""
    ctx.access.get(URLS[ctx.source_id][0])
    ctx.record_error("list reachable, parser unverified")
