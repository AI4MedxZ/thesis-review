"""One display status for the report and the project command."""
def describe(report, lang):
    def t(en, zh):
        return zh if lang == "zh" else en

    if report.get("panel_status") == "pending independent review":
        return report["mode"].title() + t(" · Scan ready. Awaiting independent reviewers.",
                                          " · 初筛完成，等待独立评审。")
    phase = report.get("deep", {}).get("phase")
    if phase == "reviewed":
        if report.get("pending_checks"):
            return t("Deep passes complete. Open checks remain. See coverage.md.",
                     "Deep 两轮审阅已完成，仍有待核实项。请查看 coverage.md。")
        return t("Deep review complete. Verify findings before submission.",
                 "Deep 审阅已完成，提交前请核对审阅意见。")
    if phase == "partial":
        return t("Reverse checks started. Review incomplete. See deep.md.",
                 "已开始反查，仍有未完成的审阅任务。请查看 deep.md。")
    if phase == "primary":
        return t("Primary review recorded. Reverse checks pending.",
                 "初审已记录，等待反查证据。")
    if report.get("review_attached"):
        return t("Reviewer notes loaded. Full review remains unverified.",
                 "已载入审阅意见，尚无法确认全文审阅已完成。")
    return t("Initial scan only. Full review and reverse checks are pending.",
             "初筛完成，全文审阅与反查尚待完成。")
