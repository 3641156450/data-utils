#!/usr/bin/env python3
"""the regionxxenterprisexxcontactxxxx - CLI xx。

xx：
  python main.py all                      # xx + clean + xx（xx，xxx）
  python main.py crawl                    # xxx
  python main.py clean                    # xcleanxxxx
  python main.py demo                     # xxxxxxxxx
  python main.py all --max-pages 1 --max-landing 3 --limit-industries 2   # xxxxx
"""
import os
import sys
import argparse

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
os.chdir(BASE)

from contacts_data.pipeline import run, load_config  # noqa: E402


def main():
    p = argparse.ArgumentParser(description="the regionxxenterprisexxcontactxxxx")
    p.add_argument("cmd", nargs="?", default="all", choices=["all", "crawl", "clean", "demo"])
    p.add_argument("--config", default=os.path.join(BASE, "config.yaml"), help="xxxxxx")
    p.add_argument("--max-pages", type=int, default=None, help="xxxxxxxxx（xxx）")
    p.add_argument("--max-landing", type=int, default=None, help="xxxxxxxxxxxx（xxx）")
    p.add_argument("--limit-industries", type=int, default=None, help="xxx N xxx（xxx）")
    p.add_argument("--fresh", action="store_true", help="xxxxxxxx，xxx")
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
        # xxxxxx config xxxx，xxxxx config xxxxxxxdata
        fresh_cfg = load_config(args.config)
        rt = fresh_cfg.get("runtime", {})
        state = os.path.join(BASE, rt.get("state_file", "data/state.json"))
        extracted = os.path.join(BASE, rt.get("extracted_file", "data/extracted.jsonl"))
        for f in (state, extracted):
            if os.path.exists(f):
                os.remove(f)
        print("[fresh] xxxxxxxxxxxx: %s, %s" % (state, extracted))

    try:
        rc = run(args.config, BASE,
                 crawl_only=(args.cmd == "crawl"),
                 clean_only=(args.cmd == "clean"),
                 max_landing_override=args.max_landing,
                 max_pages_override=args.max_pages)
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"[xx] {type(e).__name__}: {e}", file=sys.stderr)
        return 2
    print(f"[xx] xx {args.cmd} xx，xxx {rc}（0=xdata 1=xxxdata 2=xx）")
    return rc


if __name__ == "__main__":
    sys.exit(main())
