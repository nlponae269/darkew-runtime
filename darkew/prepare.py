#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Apply DARKEW Runtime's Android changes to the exact upstream release."""
import re
import subprocess
import sys
from pathlib import Path

BASE = "4dd8a9ade0fcb81839612122e55c1730877cf5cc"
ROOT = Path(sys.argv[1]).resolve()
if subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip() != BASE:
    raise SystemExit("Incorrect upstream commit; refusing to apply release-specific patches")

def edit(path, old, new):
    p = ROOT / path
    s = p.read_text()
    if old not in s:
        raise RuntimeError(f"Missing patch anchor in {path}: {old[:80]}")
    p.write_text(s.replace(old, new, 1))

# Distinct package, provider authorities, intents, JNI exports and native protocol endpoints.
tracked = subprocess.check_output(["git", "-C", str(ROOT), "ls-files", "-z"]).decode().split("\0")
for name in tracked:
    if not name or not name.startswith(("app/", "kernel/", "gpu/host/", "tools/", "scripts/", "tests/")):
        continue
    p = ROOT / name
    if not p.is_file() or p.is_symlink() or p.suffix not in (".java", ".xml", ".c", ".cpp", ".h", ".sh", ".py", ".go", ".m", ".mm"):
        continue
    try:
        s = p.read_text()
    except UnicodeDecodeError:
        continue
    n = s.replace("dev.idroid.panel", "dev.darkew.iosruntime").replace("dev/idroid/panel", "dev/darkew/iosruntime").replace("dev_idroid_panel", "dev_darkew_iosruntime")
    if n != s:
        p.write_text(n)

old = ROOT / "app/src/dev/idroid/panel"
new = ROOT / "app/src/dev/darkew/iosruntime"
new.parent.mkdir(parents=True, exist_ok=True)
old.rename(new)
prefix = "app/src/dev/darkew/iosruntime/"
edit("app/AndroidManifest.xml", 'android:label="iDroid"', 'android:label="DARKEW Runtime"')
edit(prefix + "Gpu.java", "        HZ60(R.string.settings_refresh_60", "        HZ120(R.string.settings_refresh_120, R.string.settings_refresh_120_detail, 120),\n        HZ60(R.string.settings_refresh_60")
edit(prefix + "Gpu.java", "? HZ60 : AUTO;", "? HZ60 : HZ120;")
# A 120-Hz ceiling, not a fictional frame counter; upstream bounds it by actual display modes,
# Android's peak_refresh_rate, thermal/power settings and GPU capabilities.
edit(prefix + "UpdateCheck.java", "static void onLaunch(Activity a) {", "static void onLaunch(Activity a) {\n        if (!FORK_UPDATES_ENABLED) return;")
edit(prefix + "UpdateCheck.java", "static void check(Context c, Result result) {", "static void check(Context c, Result result) {\n        if (!FORK_UPDATES_ENABLED) {\n            new Handler(Looper.getMainLooper()).post(() -> result.done(null, c.getString(R.string.darkew_update_unconfigured)));\n            return;\n        }")
edit(prefix + "UpdateCheck.java", "    private UpdateCheck() {}", "    private static final boolean FORK_UPDATES_ENABLED = false;\n    private UpdateCheck() {}")
edit(prefix + "SettingsActivity.java", 'label(head, "iDroid", 24, WHITE)', 'label(head, "DARKEW Runtime", 24, WHITE)')
edit(prefix + "SettingsActivity.java", 'static final String SITE = "https://idroid.run";', 'static final String SITE = "https://github.com/nlponae269/darkew-runtime";')
edit(prefix + "SettingsActivity.java", 'static final String SOURCE = "https://github.com/" + UpdateCheck.REPO;', 'static final String SOURCE = SITE;')
edit(prefix + "SettingsActivity.java", '"idroid.run", v -> UpdateCheck.open(this, SITE)', '"github.com/nlponae269/darkew-runtime", v -> UpdateCheck.open(this, SITE)')
edit(prefix + "SettingsActivity.java", '"github.com/" + UpdateCheck.REPO, v -> UpdateCheck.open(this, SOURCE)', '"github.com/nlponae269/darkew-runtime", v -> UpdateCheck.open(this, SOURCE)')
# Preserve the names of unchanged upstream guest helper components. They aren't our Android identity.
translations = {
    "values": ("120 Hz (performance)", "Up to 120 Hz, limited by Android, the display and GPU", "This independent fork has no automatic update server. Get builds from its GitHub repository.", "Independent GPL fork of iDroid by its original contributors. DARKEW Runtime is not affiliated with Apple, Google or the upstream developers."),
    "values-ru": ("120 Гц (производительность)", "До 120 Гц: ограничено настройками Android, экраном и GPU", "У этого форка пока нет сервера автообновлений. Сборки доступны в его репозитории GitHub.", "Независимый GPL-форк iDroid. Авторство исходного движка сохранено. DARKEW Runtime не связан с Apple, Google или авторами оригинала."),
    "values-zh": ("120 Hz（性能）", "最高 120 Hz，受 Android、屏幕与 GPU 限制", "此独立分支未配置自动更新，请在 GitHub 获取构建。", "iDroid 的独立 GPL 分支，保留原作者署名。与 Apple、Google 或原项目无关联。"),
}
for p in (ROOT / "app/res").glob("values*/strings.xml"):
    s = p.read_text()
    def brand(m):
        name, val = m.group(1), m.group(2)
        if name.startswith(("share_", "helper_", "folder_")):
            return m.group(0)
        return '<string name="' + name + '">' + val.replace("iDroid Assistant", "UPSTREAM_HELPER_SENTINEL").replace("iDroid", "DARKEW Runtime").replace("UPSTREAM_HELPER_SENTINEL", "iDroid Assistant") + "</string>"
    s = re.sub(r'<string name="([^"]+)">(.*?)</string>', brand, s, flags=re.S)
    if p.parent.name in translations:
        title, detail, update, attribution = translations[p.parent.name]
        s = re.sub(r'<string name="about_trademark">.*?</string>', '<string name="about_trademark">' + attribution + '</string>', s, count=1, flags=re.S)
        s = s.replace("</resources>", f'    <string name="settings_refresh_120">{title}</string>\n    <string name="settings_refresh_120_detail">{detail}</string>\n    <string name="darkew_update_unconfigured">{update}</string>\n</resources>')
    p.write_text(s)

# Original dark iridescent geometry, distinctly from Apple's or iDroid's interface.
palette = {"ic_launcher_background":"#07101F", "bg":"#FF0B1122","card":"#FF182337",
           "line":"#FF33415D","accent":"#FF73DDFB","info":"#FF83A9FF","glass_top":"#DD364A70",
           "glass_bottom":"#DB192238","glass_line":"#7799C9FF","segment_track":"#FF21304B",
           "segment_selected":"#FF3C5379"}
p = ROOT / "app/res/values/colors.xml"
s = p.read_text()
for k,v in palette.items():
    s = re.sub(r'(<color name="' + k + r'">)[^<]+', lambda m:m.group(1)+v, s)
p.write_text(s)

boot = """// SPDX-License-Identifier: GPL-3.0-or-later
package dev.darkew.iosruntime;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.LinearGradient;
import android.graphics.Shader;

final class BootAnimation {
    static final float INTRO = 2.4f, WIDTH = 232f, TOP = -116f, BOTTOM = 116f;
    private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path logo = new Path();
    BootAnimation() {
        logo.moveTo(-44,-57); logo.lineTo(3,-57); logo.cubicTo(80,-57,80,57,3,57);
        logo.lineTo(-44,57); logo.close();
        logo.moveTo(-15,-29); logo.lineTo(3,-29);
        logo.cubicTo(42,-29,42,29,3,29); logo.lineTo(-15,29); logo.close();
        logo.setFillType(Path.FillType.EVEN_ODD);
    }
    void draw(Canvas c, float cx, float cy, float unit, float t) {
        float a = Math.min(1f, Math.max(0f,t/0.55f));
        float e = a*a*(3f-2f*a);
        c.save(); c.translate(cx,cy); c.scale(unit,unit); c.scale(.82f+.18f*e,.82f+.18f*e);
        p.setShader(null); p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(1.7f);
        p.setColor(0x445C99FE); p.setAlpha((int)(86*e)); c.drawCircle(0,0,100,p);
        p.setStrokeWidth(3.2f); p.setStrokeCap(Paint.Cap.ROUND); p.setColor(0xFF75DEFF);
        p.setAlpha((int)(220*e)); c.drawArc(-100,-100,100,100,t*64f-90f,82f,false,p);
        p.setStyle(Paint.Style.FILL); p.setShader(new LinearGradient(-55,-65,60,65,
                new int[]{0xffd7faff,0xff69c8ff,0xff8476fa},null,Shader.TileMode.CLAMP));
        p.setAlpha((int)(255*e)); c.drawPath(logo,p);
        p.setShader(null); p.setAlpha(255); c.restore();
    }
}
"""
(ROOT / (prefix + "BootAnimation.java")).write_text(boot)
pathdata = "M33,26L55,26C91,26 91,82 55,82L33,82Z M46,39L55,39C72,39 72,69 55,69L46,69Z"
for p in (ROOT / "app/res/drawable").glob("ic_launcher_*.xml"):
    color = "#F5FAFF" if "monochrome" in p.name else "#82D9FF"
    p.write_text(f'<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108"><path android:strokeColor="{color}" android:strokeAlpha="0.5" android:strokeWidth="1.5" android:pathData="M54,15A39,39 0 1,1 54,93A39,39 0 1,1 54,15"/><path android:fillColor="{color}" android:fillType="evenOdd" android:pathData="{pathdata}"/></vector>\n')
svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 108 108"><rect width="108" height="108" rx="26" fill="#07101F"/><circle cx="54" cy="54" r="39" fill="none" stroke="#698BCB"/><path fill="#82D9FF" fill-rule="evenodd" d="' + pathdata + '"/></svg>\n'
for folder in ("assets", "site"):
    for p in (ROOT / folder).glob("idroid-*.svg"):
        p.write_text(svg)
# Prevent regenerating the old logo by mistake, but preserve the independent static assets.
(ROOT / "tools/gen_logo.py").write_text('#!/usr/bin/env python3\n# SPDX-License-Identifier: GPL-3.0-or-later\nraise SystemExit("DARKEW artwork is generated by darkew/prepare.py; do not use the upstream logo generator.")\n')
print("DARKEW changes applied to", BASE)
