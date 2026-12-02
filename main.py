#!/usr/bin/env python3
"""香港中小企业公开联系方式采集工具 - CLI 入口。

用法：
  python main.py all                      # 抓取 + 清洗 + 导出（默认，全行业）
  python main.py crawl                    # 只抓取
  python main.py clean                    # 只清洗去重导出
  python main.py demo                     # 内置样例跑通全流程
  python main.py all --max-pages 1 --max-landing 3 --limit-industries 2   # 小样本试跑
"""
import os
import sys
import argparse

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
os.chdir(BASE)

from hk_contacts.pipeline import run, load_config  # noqa: E402


def main():
    p = argparse.ArgumentParser(description="香港中小企业公开联系方式采集工具")
    p.add_argument("cmd", nargs="?", default="all", choices=["all", "crawl", "clean", "demo"])
    p.add_argument("--config", default=os.path.join(BASE, "config.yaml"), help="配置文件路径")
    p.add_argument("--max-pages", type=int, default=None, help="覆盖每关键词翻页数（试跑用）")
    p.add_argument("--max-landing", type=int, default=None, help="覆盖每关键词跟进落地页数（试跑用）")
    p.add_argument("--limit-industries", type=int, default=None, help="只跑前 N 个行业（试跑用）")
    p.add_argument("--fresh", action="store_true", help="忽略断点续传状态，重新抓")
    args = p.parse_args()

    if args.cmd == "demo":
        import yaml
        cfg = load_config(args.config)
        for s in cfg["sources"]:
            s["enabled"] = s["name"] == "demo_local"
        demo_cfg = os.path.join(BASE, "config.demo.yaml")
        with open(demo_cfg, "w", encoding="utf-8") as f:
            yaml.safe_dump(cfg, f, allow_unicode=True)
        args.config = demo_cfg

    if args.limit_industries is not None:
        import yaml
        cfg = load_config(args.config)
        cfg["target_industries"] = cfg.get("target_industries", [])[:args.limit_industries]
        trial_cfg = os.path.join(BASE, "config.trial.yaml")
        with open(trial_cfg, "w", encoding="utf-8") as f:
            yaml.safe_dump(cfg, f, allow_unicode=True)
        args.config = trial_cfg

    if args.fresh:
        # 从实际使用的 config 读取路径，避免自定义 config 试跑时误删正式数据
        fresh_cfg = load_config(args.config)
        rt = fresh_cfg.get("runtime", {})
        state = os.path.join(BASE, rt.get("state_file", "data/state.json"))
        extracted = os.path.join(BASE, rt.get("extracted_file", "data/extracted.jsonl"))
        for f in (state, extracted):
            if os.path.exists(f):
                os.remove(f)
        print("[fresh] 已清空断点状态与中间结果: %s, %s" % (state, extracted))

    try:
        rc = run(args.config, BASE,
                 crawl_only=(args.cmd == "crawl"),
                 clean_only=(args.cmd == "clean"),
                 max_landing_override=args.max_landing,
                 max_pages_override=args.max_pages)
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"[失败] {type(e).__name__}: {e}", file=sys.stderr)
        return 2
    print(f"[完成] 命令 {args.cmd} 结束，退出码 {rc}（0=有数据 1=无有效数据 2=异常）")
    return rc


if __name__ == "__main__":
    sys.exit(main())
