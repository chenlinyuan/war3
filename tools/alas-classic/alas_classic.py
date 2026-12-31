from __future__ import annotations

import argparse
import queue
import sys
import threading
import time
from pathlib import Path

from classic_build import build
from classic_version import APP_VERSION, BUILD_TIME


def _default_output(source: Path) -> Path:
    return source.with_name(source.stem + "_classic_artifacts" + source.suffix)


def _default_work(source: Path) -> Path:
    return (
        Path.cwd()
        / ".alas-classic-work"
        / (source.stem + "-" + time.strftime("%Y%m%d-%H%M%S"))
    )


def run_cli(args: argparse.Namespace) -> int:
    source = Path(args.source).resolve()
    output = (
        Path(args.output).resolve()
        if args.output
        else _default_output(source)
    )
    work = (
        Path(args.work).resolve()
        if args.work
        else _default_work(source)
    )
    standalone = bool(getattr(args, "warglaive_skill_only", False))
    report = build(
        source,
        output,
        work,
        include_wings=not args.no_wings and not standalone,
        include_hand=not args.no_hand and not standalone,
        include_frostmourne=not args.no_frostmourne and not standalone,
        include_warglaive=standalone or not args.no_warglaive,
        include_terminals=not args.no_terminals and not standalone,
        include_shops=not args.no_shops and not standalone,
        standalone_warglaive_skill=standalone,
        run_doctor=not args.no_doctor,
    )
    print(
        f"ALAS Classic {APP_VERSION}"
        f"｜打包时间 {BUILD_TIME}"
    )
    print("source:", report.source)
    print("output:", report.output)
    print("bytes:", report.output_bytes)
    print("sha256:", report.output_sha256)
    print("script_bytes:", report.script_bytes)
    print("Doctor:", report.doctor_verdict, "blockers=", report.doctor_blockers)
    return 0


def run_gui() -> int:
    try:
        import tkinter as tk
        from tkinter import filedialog, messagebox, ttk
        from tkinter.scrolledtext import ScrolledText
    except Exception as exc:
        print("Tk GUI unavailable:", exc)
        return 2

    root = tk.Tk()
    root.title(
        f"ALAS Classic {APP_VERSION}"
        f"｜打包时间 {BUILD_TIME}"
    )
    root.geometry("860x620")
    root.minsize(760, 540)

    source_var = tk.StringVar()
    output_var = tk.StringVar()
    wings_var = tk.BooleanVar(value=True)
    hand_var = tk.BooleanVar(value=True)
    frost_var = tk.BooleanVar(value=True)
    warglaive_var = tk.BooleanVar(value=True)
    warglaive_skill_var = tk.BooleanVar(value=False)
    terminal_var = tk.BooleanVar(value=True)
    shops_var = tk.BooleanVar(value=True)
    doctor_var = tk.BooleanVar(value=True)
    status_var = tk.StringVar(
        value="四翼、三神器、工程终端、宝库与秘石合成"
    )
    events: queue.Queue[tuple[str, str]] = queue.Queue()

    frame = ttk.Frame(root, padding=16)
    frame.pack(fill="both", expand=True)
    frame.columnconfigure(1, weight=1)

    ttk.Label(
        frame,
        text="ALAS Classic",
        font=("Microsoft YaHei UI", 18, "bold"),
    ).grid(row=0, column=0, columnspan=2, sticky="w")
    ttk.Label(
        frame,
        text=(
            f"版本 {APP_VERSION}"
            f"｜打包时间 {BUILD_TIME}"
        ),
        font=("Microsoft YaHei UI", 10, "bold"),
        foreground="#666666",
    ).grid(row=0, column=2, sticky="e")
    ttk.Label(
        frame,
        text=(
            "独立 1.27 JASS 单图工具；物品技能进入物品栏，"
            "不修改现有 ALAS 主工具。"
        ),
    ).grid(row=1, column=0, columnspan=3, sticky="w", pady=(2, 12))

    ttk.Label(frame, text="源地图").grid(row=2, column=0, sticky="w")
    ttk.Entry(frame, textvariable=source_var).grid(
        row=2, column=1, sticky="ew", padx=8
    )

    def choose_source() -> None:
        name = filedialog.askopenfilename(
            title="选择经典版地图",
            filetypes=[("Warcraft III map", "*.w3x *.w3m")],
        )
        if not name:
            return
        source = Path(name)
        source_var.set(str(source))
        output_var.set(str(_default_output(source)))

    ttk.Button(frame, text="浏览", command=choose_source).grid(
        row=2, column=2
    )
    ttk.Label(frame, text="输出地图").grid(
        row=3, column=0, sticky="w", pady=(8, 0)
    )
    ttk.Entry(frame, textvariable=output_var).grid(
        row=3, column=1, sticky="ew", padx=8, pady=(8, 0)
    )

    def choose_output() -> None:
        current = source_var.get()
        initial = (
            _default_output(Path(current))
            if current
            else Path.cwd() / "alas-classic.w3x"
        )
        name = filedialog.asksaveasfilename(
            title="保存经典神器版地图",
            initialdir=str(initial.parent),
            initialfile=initial.name,
            defaultextension=".w3x",
            filetypes=[("Warcraft III map", "*.w3x *.w3m")],
        )
        if name:
            output_var.set(name)

    ttk.Button(frame, text="浏览", command=choose_output).grid(
        row=3, column=2, pady=(8, 0)
    )

    options = ttk.LabelFrame(frame, text="包含内容", padding=10)
    options.grid(
        row=4, column=0, columnspan=3, sticky="ew", pady=(14, 0)
    )
    ttk.Checkbutton(
        options,
        text="四翼 I100 / I101 / I102 / I104",
        variable=wings_var,
    ).grid(row=0, column=0, sticky="w")
    ttk.Checkbutton(
        options,
        text="魔神之握 I103",
        variable=hand_var,
    ).grid(row=0, column=1, sticky="w", padx=24)
    ttk.Checkbutton(
        options,
        text="霜之哀伤 I105",
        variable=frost_var,
    ).grid(row=0, column=2, sticky="w")
    ttk.Checkbutton(
        options,
        text="宝库与秘石合成",
        variable=shops_var,
    ).grid(row=1, column=0, sticky="w", pady=(8, 0))
    ttk.Checkbutton(
        options,
        text="Alpha / 卓越工程终端 I10B / I10D",
        variable=terminal_var,
    ).grid(row=1, column=1, sticky="w", padx=24, pady=(8, 0))
    ttk.Checkbutton(
        options,
        text="埃辛诺斯战刃 I106",
        variable=warglaive_var,
    ).grid(row=1, column=2, sticky="w", pady=(8, 0))
    ttk.Checkbutton(
        options,
        text="运行 Map Doctor 1.27",
        variable=doctor_var,
    ).grid(row=2, column=0, sticky="w", pady=(8, 0))
    ttk.Checkbutton(
        options,
        text="仅移植雷霆冲锋技能（忽略其他选项）",
        variable=warglaive_skill_var,
    ).grid(row=2, column=1, sticky="w", padx=24, pady=(8, 0))

    ttk.Label(
        frame,
        text="不包含通用天赋和天赋重修之书；不启动游戏。",
        foreground="#7a4a00",
    ).grid(row=5, column=0, columnspan=3, sticky="w", pady=(10, 0))

    buttons = ttk.Frame(frame)
    buttons.grid(
        row=6, column=0, columnspan=3, sticky="ew", pady=(12, 8)
    )
    build_button = ttk.Button(buttons, text="开始构建")
    build_button.pack(side="left")
    status = ttk.Label(buttons, textvariable=status_var)
    status.pack(side="left", padx=14)

    log = ScrolledText(frame, height=20, wrap="word")
    log.grid(
        row=7, column=0, columnspan=3, sticky="nsew"
    )
    frame.rowconfigure(7, weight=1)

    def append_log(text: str) -> None:
        log.insert("end", text + "\n")
        log.see("end")

    def poll() -> None:
        try:
            while True:
                kind, text = events.get_nowait()
                if kind == "log":
                    append_log(text)
                elif kind == "done":
                    status_var.set("构建完成")
                    build_button.configure(state="normal")
                    messagebox.showinfo("ALAS Classic", text)
                elif kind == "error":
                    status_var.set("构建失败")
                    build_button.configure(state="normal")
                    append_log(text)
                    messagebox.showerror("ALAS Classic", text)
        except queue.Empty:
            pass
        root.after(100, poll)

    def start_build() -> None:
        source = Path(source_var.get()).resolve()
        output = Path(output_var.get()).resolve()
        if not source_var.get() or not output_var.get():
            messagebox.showwarning("ALAS Classic", "请选择源地图和输出路径。")
            return
        standalone = warglaive_skill_var.get()
        if not standalone and shops_var.get() and not wings_var.get():
            messagebox.showwarning(
                "ALAS Classic",
                "宝库包含四翼合成配方，请同时启用四翼。",
            )
            return
        if not source.is_file():
            messagebox.showerror("ALAS Classic", "源地图不存在。")
            return
        build_button.configure(state="disabled")
        status_var.set("构建中...")
        log.delete("1.0", "end")

        def worker() -> None:
            try:
                events.put(("log", "源地图: " + str(source)))
                report = build(
                    source,
                    output,
                    _default_work(source),
                    include_wings=wings_var.get() and not standalone,
                    include_hand=hand_var.get() and not standalone,
                    include_frostmourne=frost_var.get() and not standalone,
                    include_warglaive=standalone or warglaive_var.get(),
                    include_terminals=terminal_var.get() and not standalone,
                    include_shops=shops_var.get() and not standalone,
                    standalone_warglaive_skill=standalone,
                    run_doctor=doctor_var.get(),
                )
                events.put((
                    "done",
                    "构建完成\n\n%s\n\nSHA-256:\n%s"
                    % (report.output, report.output_sha256),
                ))
            except Exception as exc:
                events.put(("error", str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    build_button.configure(command=start_build)
    poll()
    root.mainloop()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="ALAS Classic 1.27 artifact map builder"
    )
    parser.add_argument(
        "--version",
        action="version",
        version=(
            f"ALAS Classic {APP_VERSION}"
            f"｜打包时间 {BUILD_TIME}"
        ),
    )
    parser.add_argument("--cli", action="store_true")
    parser.add_argument("--source")
    parser.add_argument("--output")
    parser.add_argument("--work")
    parser.add_argument("--no-wings", action="store_true")
    parser.add_argument("--no-hand", action="store_true")
    parser.add_argument("--no-frostmourne", action="store_true")
    parser.add_argument("--no-warglaive", action="store_true")
    parser.add_argument("--warglaive-skill-only", action="store_true")
    parser.add_argument("--no-terminals", action="store_true")
    parser.add_argument("--no-shops", action="store_true")
    parser.add_argument("--no-doctor", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.warglaive_skill_only and args.no_warglaive:
        parser.error("--warglaive-skill-only conflicts with --no-warglaive")
    if args.cli:
        if not args.source:
            parser.error("--cli requires --source")
        return run_cli(args)
    if args.source:
        return run_cli(args)
    return run_gui()


if __name__ == "__main__":
    raise SystemExit(main())
