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


# ===== DARKEW RUNTIME / redesign + verified driver-routing profile =====
# Android shell only; Apple firmware, guest interfaces and guest applications are not copied or re-skinned.
dark = {
    "ic_launcher_background":"#171125","bg":"#FF100E19","card":"#FF211B31","line":"#FF443B59",
    "text_primary":"#FFF5F2FF","text_secondary":"#FFBAB1CF","accent":"#FFD9CEFF","ok":"#FF9DE8B9",
    "info":"#FFAF9EFF","warn":"#FFFFCB80","error":"#FFFF858F",
    "glass_top":"#F03A3055","glass_bottom":"#F01B172B","glass_line":"#888F79BC",
    "dialog_message":"#FFE0D9F2","dialog_input_fill":"#FF2A233C","segment_track":"#FF262037",
    "segment_selected":"#FF55466F","quick_ripple":"#44D9CEFF","quick_tile_top":"#806A568D",
    "quick_tile_bottom":"#80221D35","quick_tile_stroke":"#66AC96DE","quick_handle_top":"#DC665487",
    "quick_handle_bottom":"#DD262039","quick_power_top":"#887C4659","quick_power_bottom":"#88362038",
    "quick_power_icon":"#FFFFA5A9","quick_power_ring":"#99FFB0B7","quick_power_progress":"#FFFF969F",
}
light = {
    "ic_launcher_background":"#171125","bg":"#FFF3F0FB","card":"#FFFFFFFF","line":"#FFDAD3E8",
    "text_primary":"#FF221B35","text_secondary":"#FF625875","accent":"#FF5940A3","ok":"#FF24794C",
    "info":"#FF5D4AB0","warn":"#FF975A17","error":"#FFA62546",
    "glass_top":"#FDFDFBFF","glass_bottom":"#F1E9F1FF","glass_line":"#88B6A3DD",
    "dialog_message":"#FF463B5B","dialog_input_fill":"#FFF2ECFA","segment_track":"#FFEAE4F4",
    "segment_selected":"#FFD7C9F0","quick_ripple":"#445940A3","quick_tile_top":"#A0FDFBFF",
    "quick_tile_bottom":"#A0E4D9F8","quick_tile_stroke":"#88B6A3DD",
    "quick_handle_top":"#E8F8F3FF","quick_handle_bottom":"#E8E3D8F7",
}
for p in (ROOT / "app/res").glob("values*/colors.xml"):
    pal = light if p.parent.name == "values-notnight" else dark
    s = p.read_text()
    for k,v in pal.items():
        s = re.sub(r'(<color name="' + k + r'">)[^<]+', lambda m:m.group(1)+v, s)
    p.write_text(s)

# Completely new reusable shell: dimensional panels, stepped onboarding, comfortable controls,
# strong typographic hierarchy. Keep UI child structure used by search/accessibility callbacks.
edit(prefix+"Ui.java", "radius = dp(22);\n        rowHeight = dp(58);", "radius = dp(16);\n        rowHeight = dp(66);")
edit(prefix+"Ui.java", "    /** The guide's words, for the device", """    GradientDrawable surface(int fill, int stroke, float corner) {
        GradientDrawable d = new GradientDrawable(
                GradientDrawable.Orientation.TL_BR,
                new int[] {tint(fill, ThemePrefs.isDark(a) ? .045f : .03f), fill});
        d.setCornerRadius(dp(corner));
        d.setStroke(Math.max(1, dp(1)), stroke);
        return d;
    }

    GradientDrawable backdrop() {
        int base = bg;
        int glow = ThemePrefs.isDark(a) ? tint(base,.065f) : shade(base,.035f);
        return new GradientDrawable(GradientDrawable.Orientation.TR_BL, new int[] {glow,base,base});
    }

    void hero(LinearLayout parent, String headline, String detail, String footer) {
        LinearLayout h = new LinearLayout(a);
        h.setOrientation(LinearLayout.VERTICAL);
        h.setPadding(dp(20),dp(17),dp(20),dp(17));
        h.setBackground(surface(card,accent,20));
        h.setClipToOutline(true);
        TextView title = label(h, headline, 24, textPrimary);
        title.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));
        title.setLetterSpacing(-.025f);
        if (detail != null) {
            TextView subtitle = label(h,detail,14,textSecondary);
            subtitle.setPadding(0,dp(6),0,0);
        }
        if (footer != null) {
            TextView summary = label(h,footer,13,accent);
            summary.setTypeface(Typeface.MONOSPACE);
            summary.setPadding(0,dp(14),0,0);
        }
        parent.addView(h,wrap(dp(10)));
    }

    private Drawable buttonSurface(int fill, int border) {
        return new RippleDrawable(ColorStateList.valueOf(0x33FFFFFF),surface(fill,border,14),null);
    }

    /** The guide's words, for the device""")
edit(prefix+"Ui.java", "h.setPadding(dp(18), dp(14), dp(18), dp(2));", """h.setPadding(dp(3), dp(18), dp(3), dp(4));
            h.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));
            h.setLetterSpacing(.035f);""")
edit(prefix+"Ui.java", """        GradientDrawable bgDrawable = new GradientDrawable();
        bgDrawable.setColor(card);
        bgDrawable.setCornerRadius(radius);
        if (stroke != 0) bgDrawable.setStroke(dp(2), stroke);
        g.setBackground(bgDrawable);""", """        GradientDrawable bgDrawable = surface(card,stroke != 0 ? stroke : line,16);
        if (stroke != 0) bgDrawable.setStroke(dp(2),stroke);
        g.setBackground(bgDrawable);""")
edit(prefix+"Ui.java","lp.topMargin = dp(heading != null ? 6 : 12);","lp.topMargin = dp(heading != null ? 8 : 10);")
edit(prefix+"Ui.java","leading.setColorFilter(Color.WHITE);","leading.setColorFilter(accent);")
edit(prefix+"Ui.java","""        bg.setCornerRadius(dp(11));
        bg.setColor(color);
        leading.setBackground(bg);
        LinearLayout.LayoutParams iconParams = new LinearLayout.LayoutParams(dp(35), dp(35));""","""        bg.setCornerRadius(dp(13));
        bg.setColor((color & 0xFFFFFF) | 0x22000000);
        bg.setStroke(Math.max(1,dp(1)),line);
        leading.setBackground(bg);
        LinearLayout.LayoutParams iconParams = new LinearLayout.LayoutParams(dp(41), dp(41));""")
edit(prefix+"Ui.java", "label(texts, label, 17, textPrimary);", "label(texts, label, 16, textPrimary).setTypeface(Typeface.create(\"sans-serif-medium\",Typeface.NORMAL));")
edit(prefix+"Ui.java", """        b.setBackgroundTintList(ColorStateList.valueOf(card));
        b.setTextColor(accent);""", """        b.setBackgroundTintList(null);
        b.setBackground(buttonSurface(card,line));
        b.setMinHeight(dp(48));
        b.setPadding(dp(15),dp(9),dp(15),dp(9));
        b.setTextColor(accent);""")
edit(prefix+"Ui.java", """        b.setBackgroundTintList(ColorStateList.valueOf(accent));
        b.setTextColor(Color.BLACK);
        b.setMinWidth(dp(120));""", """        b.setBackgroundTintList(null);
        b.setBackground(buttonSurface(accent,accent));
        b.setTextColor(Color.luminance(accent) > .45 ? 0xFF211B31 : Color.WHITE);
        b.setMinWidth(dp(132));
        b.setMinHeight(dp(52));
        b.setPadding(dp(18),dp(8),dp(18),dp(8));
        b.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));""")
edit(prefix+"Ui.java", """        b.setBackgroundTintList(ColorStateList.valueOf(bg));
        b.setTextColor(textSecondary);""", """        b.setBackgroundTintList(null);
        b.setBackground(buttonSurface(card,line));
        b.setTextColor(textPrimary);
        b.setPadding(dp(16),dp(8),dp(16),dp(8));
        b.setMinHeight(dp(52));""")

# A model-specific rule doesn't pretend the GPU probe passed. It fixes automatic candidate
# selection when Android refuses stat() on the Mali kbase node, and avoids Adreno-only Turnip.
edit(prefix+"Gpu.java", "    private static boolean prefersTurnipSoc() {", """    static boolean xiaomi15TMali() {
        String model = Build.MODEL == null ? "" : Build.MODEL.trim();
        return "25069PTEBG".equalsIgnoreCase(model) || "Xiaomi 15T".equalsIgnoreCase(model);
    }

    static boolean panvkAvailable(Context c) { return hasDriver(c, Driver.PANVK); }

    static String lastDriver(Context c) {
        List<String> record = Kernel.lines(new File(Kernel.home(c), DRIVER));
        if (record.size() < 2 || !stamp(c).equals(record.get(1))) return c.getString(R.string.darkew_gpu_not_tested);
        for (Driver d : Driver.values()) if (d.id.equals(record.get(0))) {
            String mode = record.size() >= 3 && !record.get(2).isEmpty() ? " · " + record.get(2) : "";
            return (d == Driver.SYSTEM ? c.getString(R.string.darkew_gpu_native) : d.label) + mode;
        }
        return c.getString(R.string.darkew_gpu_not_tested);
    }

    static String profileSummary(Context c) {
        return c.getString(R.string.darkew_gpu_status, lastDriver(c), Math.round(allowedRate(c,false)));
    }

    // Only the known G720 phone is allowed the extra candidate when /dev/mali0 is hidden.
    // The host still opens Vulkan and validates the real feature floor on every attempt.
    static boolean maliCandidate(boolean visibleNode, boolean detected15T) {
        return visibleNode || detected15T;
    }

    private static boolean prefersTurnipSoc() {""")
edit(prefix+"Gpu.java", "if (hasDriver(c, Driver.TURNIP)) modes.add(DriverMode.TURNIP);",
     "if (!xiaomi15TMali() && hasDriver(c, Driver.TURNIP)) modes.add(DriverMode.TURNIP);")
edit(prefix+"Gpu.java", "return hasDriver(c, Driver.TURNIP);\n    }\n\n    private static List<String> driver",
     "return !xiaomi15TMali() && hasDriver(c, Driver.TURNIP);\n    }\n\n    private static List<String> driver")
edit(prefix+"Gpu.java", """        if (hasDriver(c, Driver.TURNIP)) available.add(Driver.TURNIP);
        DriverMode pref = policy.driver;
        if (includePanvk(hasDriver(c, Driver.PANVK), hasMaliKbase(), pref))
            available.add(Driver.PANVK);""", """        boolean g720 = xiaomi15TMali();
        if (!g720 && hasDriver(c, Driver.TURNIP)) available.add(Driver.TURNIP);
        DriverMode pref = g720 && policy.driver == DriverMode.TURNIP ? DriverMode.AUTO : policy.driver;
        if (includePanvk(hasDriver(c, Driver.PANVK), maliCandidate(hasMaliKbase(), g720), pref))
            available.add(Driver.PANVK);""")
edit(prefix+"Gpu.java", "return orderDrivers(available, pref, preferTurnip, saved, currentStamp);", """// A real device-lost report from a previous native boot is reason to try PanVK first
        // in automatic mode, not to blindly reuse the last driver that opened Vulkan.
        if (g720 && pref == DriverMode.AUTO && available.contains(Driver.PANVK)
                && saved.size() >= 2 && currentStamp.equals(saved.get(1))
                && "system".equals(saved.get(0)) && home != null
                && says(new File(home,"gpu-host.log"),0,"(rt-device-lost)")) {
            return orderDrivers(available,DriverMode.PANVK,false,saved,currentStamp);
        }
        return orderDrivers(available, pref, preferTurnip, saved, currentStamp);""")

# Rebuild setup's visual hierarchy, with progress and live hardware-profile/retry controls.
sa = prefix+"SetupActivity.java"
edit(sa,"private TextView stepLabel, title;","private TextView stepLabel, title;\n    private ProgressBar stepRail;")
edit(sa,"root.setBackgroundColor(ui.bg);","root.setBackground(ui.backdrop());")
edit(sa,"int pad = dp(24);\n        root.setPadding(pad, dp(32), pad, dp(16));","int pad = dp(19);\n        root.setPadding(pad, dp(26), pad, dp(16));")
edit(sa,"""        stepLabel = text(root, "", 13, GREY);
        title = text(root, "", 28, WHITE);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        title.setPadding(0, dp(4), 0, dp(16));""","""        stepLabel = text(root, "", 12, ui.accent);
        stepLabel.setTypeface(Typeface.MONOSPACE);
        stepRail = ui.progress(root,dp(6));
        stepRail.setMax(100);
        title = text(root, "", 32, WHITE);
        title.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));
        title.setLetterSpacing(-.035f);
        title.setPadding(0, dp(12), 0, dp(15));""")
edit(sa,"        stepLabel.setVisibility(n <= 0 ? View.GONE : View.VISIBLE);", """        stepRail.setProgress(of > 0 ? Math.max(0,100*n/of) : 0);
        stepRail.setVisibility(n <= 0 ? View.GONE : View.VISIBLE);
        stepLabel.setVisibility(n <= 0 ? View.GONE : View.VISIBLE);""")
edit(sa,"        bar.setPadding(0, dp(12), 0, 0);","        bar.setPadding(dp(7), dp(9), dp(7), dp(7));\n        bar.setBackground(ui.surface(ui.card,ui.line,18));")
edit(sa,"        text(body, getText(R.string.welcome_body), 16, WHITE);","""        ui.hero(body,"DARKEW Runtime",getString(R.string.darkew_intro),Gpu.xiaomi15TMali() ? "Xiaomi 15T · Mali-G720" : null);
        text(body, getText(R.string.welcome_body), 15, WHITE);""")
edit(sa,"row.setPadding(dp(16), dp(12), dp(16), dp(12));\n        GradientDrawable bg = new GradientDrawable();\n        bg.setColor(CARD);\n        bg.setCornerRadius(dp(12));\n        if (chosen) bg.setStroke(dp(2), GREEN);","""row.setPadding(dp(17), dp(15), dp(17), dp(15));
        GradientDrawable bg = ui.surface(CARD,chosen ? ui.accent : ui.line,16);
        if (chosen) bg.setStroke(dp(2),ui.accent);""")
edit(sa,"        text(body, getString(R.string.gpu_body), 16, WHITE);","""        if (Gpu.xiaomi15TMali()) {
            ui.hero(body,"Mali-G720",getString(R.string.darkew_gpu_profile),Gpu.profileSummary(this));
        }
        text(body, getString(R.string.gpu_body), 15, WHITE);""")
edit(sa,"        if (blocked) sayWhatChanged();\n        if (gpu == Gpu.Probe.NO_HOST", """        if (blocked) sayWhatChanged();
        if (Gpu.xiaomi15TMali() && !probing) {
            // The profile can be retested after changing the candidate order. No fake verdict;
            // this invokes the same off-main-thread gpu-host probe used for boot eligibility.
            if (Gpu.panvkAvailable(this)) button(body,getString(R.string.darkew_try_panvk), v -> retryGpu(Gpu.DriverMode.PANVK));
            button(body,getString(R.string.darkew_try_native),v -> retryGpu(Gpu.DriverMode.SYSTEM));
            button(body,getString(R.string.darkew_try_auto),v -> retryGpu(Gpu.DriverMode.AUTO));
            if (bootRefused() && !gpu.cpuRendering() && Kernel.hasFirmware(this)) {
                button(body,getString(R.string.darkew_retry_boot),v -> {
                    startActivity(new Intent(this,MainActivity.class));
                    finish();
                });
            }
        }
        if (gpu == Gpu.Probe.NO_HOST""")
edit(sa,"    private void gpu() {","""    private void retryGpu(Gpu.DriverMode mode) {
        if (probing) return;
        mode.save(this);
        gpu = null;
        gpuFor = null;
        render();
    }

    private void gpu() {""")

# Settings now uses a console card and individual tiles rather than a single grouped list.
ss=prefix+"SettingsActivity.java"
edit(ss,"root.setBackgroundColor(ui.bg);","root.setBackground(ui.backdrop());")
edit(ss,"bar.setPadding(dp(8), dp(12), dp(16), dp(4));","bar.setPadding(dp(14), dp(14), dp(19), dp(10));")
edit(ss,"title.setTypeface(Typeface.DEFAULT_BOLD);","title.setTypeface(Typeface.create(\"sans-serif-medium\",Typeface.NORMAL));\n        title.setLetterSpacing(-.035f);")
edit(ss,"title.setTextSize(page == Page.MAIN ? 34 : 28);","title.setTextSize(page == Page.MAIN ? 30 : 26);")
edit(ss,"body.setPadding(dp(16), dp(8), dp(16), dp(24));","body.setPadding(dp(19), dp(8), dp(19), dp(28));")
edit(ss,"        addHomeSearch();\n        buildSearchIndex();\n        Device current = Device.current(this);","""        addHomeSearch();
        buildSearchIndex();
        Device current = Device.current(this);
        ui.hero(body,"DARKEW Runtime",current.name + " · " + current.system + " " + current.version,
                Gpu.xiaomi15TMali() ? "Mali-G720 · " + Gpu.profileSummary(this) : getString(R.string.settings_version,version()));""")
edit(ss,"        ui.leadingRow(g, R.drawable.ic_ui_home_display, indigo,", "        g = group(null);\n        ui.leadingRow(g, R.drawable.ic_ui_home_display, indigo,")
edit(ss,"        if (available(Page.CONTROLS))\n            ui.leadingRow(g, R.drawable.ic_ui_home_controls", "        if (available(Page.CONTROLS))\n            ui.leadingRow(group(null), R.drawable.ic_ui_home_controls")
edit(ss,"        if (available(Page.APPS))\n            ui.leadingRow(g, R.drawable.ic_ui_home_apps", "        if (available(Page.APPS))\n            ui.leadingRow(group(null), R.drawable.ic_ui_home_apps")
edit(ss,"        if (available(Page.HARDWARE))\n            ui.leadingRow(g, R.drawable.ic_ui_home_hardware", "        if (available(Page.HARDWARE))\n            ui.leadingRow(group(null), R.drawable.ic_ui_home_hardware")
edit(ss,"        ui.leadingRow(g, R.drawable.ic_ui_home_language, cyan,", "        ui.leadingRow(group(null), R.drawable.ic_ui_home_language, cyan,")
edit(ss,"bg.setCornerRadius(dp(27));\n        bg.setColor(getColor(R.color.segment_track));","bg.setCornerRadius(dp(15));\n        bg.setColor(getColor(R.color.segment_track));\n        bg.setStroke(dp(1),ui.line);")
edit(ss,"        title.setText(R.string.settings_cat_display);","""        title.setText(R.string.settings_cat_display);
        if (Gpu.xiaomi15TMali()) {
            ui.hero(body,"Mali-G720",getString(R.string.darkew_gpu_profile),Gpu.profileSummary(this));
        }""")
# New dialog visual language: off-center, denser heading, more restrained radius.
edit(prefix+"Dialogs.java","bg.setCornerRadius(dp(22));","bg.setCornerRadius(dp(17));")
edit(prefix+"Dialogs.java","titleView.setTextSize(TypedValue.COMPLEX_UNIT_SP, 18);","titleView.setTextSize(TypedValue.COMPLEX_UNIT_SP, 21);")
edit(prefix+"Dialogs.java","titleView.setGravity(Gravity.CENTER);","titleView.setGravity(Gravity.START);")

# Localized strings (other Android locales have the English fallback).
strings = {
"values": {
"darkew_intro":"Native compatibility runtime",
"darkew_gpu_profile":"Xiaomi 15T profile: native Vulkan first, PanVK fallback. Actual device initialization decides compatibility.",
"darkew_gpu_status":"Last accepted: %1$s · panel limit %2$d Hz",
"darkew_gpu_not_tested":"not tested",
"darkew_gpu_native":"native Vulkan",
"darkew_try_panvk":"Test PanVK first",
"darkew_try_native":"Test native Vulkan first",
"darkew_try_auto":"Repeat automatic test",
"darkew_retry_boot":"Retry guest boot",
},
"values-ru":{
"darkew_intro":"Среда нативной совместимости",
"darkew_gpu_profile":"Профиль Xiaomi 15T: системный Vulkan, затем PanVK. Совместимость определяет реальная инициализация GPU.",
"darkew_gpu_status":"Последний драйвер: %1$s · предел экрана %2$d Гц",
"darkew_gpu_not_tested":"не проверен",
"darkew_gpu_native":"системный Vulkan",
"darkew_try_panvk":"Проверить сначала PanVK",
"darkew_try_native":"Проверить сначала системный Vulkan",
"darkew_try_auto":"Повторить автопроверку",
"darkew_retry_boot":"Повторить запуск гостевой системы",
}}
for folder,values in strings.items():
    p=ROOT/"app/res"/folder/"strings.xml"
    s=p.read_text()
    s=s.replace("</resources>","".join(f'    <string name="{k}">{v}</string>\n' for k,v in values.items())+"</resources>")
    p.write_text(s)

# New launcher artwork, original angular folded prism and a softly rotating boot emblem.
mark = "M54,18L86,36L86,70L54,90L22,70L22,36Z M54,37L69,46L69,60L54,70L39,60L39,46Z"
for p in (ROOT/"app/res/drawable").glob("ic_launcher_*.xml"):
    color="#FFFFFF" if "monochrome" in p.name else "#D9CEFF"
    p.write_text(f'<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108"><path android:fillColor="{color}" android:fillType="evenOdd" android:pathData="{mark}"/><path android:fillColor="{color}" android:fillAlpha="0.6" android:pathData="M54,18L54,37L69,46L86,36Z M22,70L39,60L54,70L54,90Z"/></vector>\n')
boot2 = """// SPDX-License-Identifier: GPL-3.0-or-later
package dev.darkew.iosruntime;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.LinearGradient;
import android.graphics.Shader;
final class BootAnimation {
    static final float INTRO=2.2f, WIDTH=232f, TOP=-116f, BOTTOM=116f;
    private final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path prism=new Path();
    BootAnimation(){ polygon(80); polygon(34); prism.setFillType(Path.FillType.EVEN_ODD); }
    private void polygon(float r){
        for(int i=0;i<6;i++) {
            double a=Math.PI*(i/3.0-.5);
            float x=(float)Math.cos(a)*r,y=(float)Math.sin(a)*r;
            if(i==0) prism.moveTo(x,y); else prism.lineTo(x,y);
        }
        prism.close();
    }
    void draw(Canvas c,float cx,float cy,float unit,float t){
        float a=Math.min(1f,Math.max(0f,t/.7f));
        float e=a*a*(3f-2f*a);
        c.save();c.translate(cx,cy);c.scale(unit,unit);c.scale(.7f+.3f*e,.7f+.3f*e);
        p.setShader(null);p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(1.7f);
        p.setColor(0xFF544771);p.setAlpha((int)(135*e));c.drawCircle(0,0,103,p);
        p.setColor(0xFFD9CEFF);p.setAlpha((int)(230*e));
        p.setStrokeWidth(3.2f);p.setStrokeCap(Paint.Cap.ROUND);
        c.drawArc(-103,-103,103,103,t*95f-90f,56f,false,p);
        c.rotate(-30f*(1f-e));
        p.setStyle(Paint.Style.FILL);p.setShader(new LinearGradient(-72,-80,72,80,
            new int[]{0xfff8efff,0xffc3adff,0xff7963c8},null,Shader.TileMode.CLAMP));
        p.setAlpha((int)(255*e));c.drawPath(prism,p);
        p.setShader(null);p.setAlpha(255);c.restore();
    }
}
"""
(ROOT/(prefix+"BootAnimation.java")).write_text(boot2)
print("DARKEW v2 visual system and Xiaomi 15T Mali candidate routing applied")
svg2='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 108 108"><rect width="108" height="108" rx="19" fill="#171125"/><path fill="#D9CEFF" fill-rule="evenodd" d="'+mark+'"/><path fill="#A38AE3" d="M54,18L54,37L69,46L86,36Z M22,70L39,60L54,70L54,90Z"/></svg>\n'
for folder in ("assets","site"):
    for p in (ROOT/folder).glob("idroid-*.svg"):
        p.write_text(svg2)

# V3: native DARKEW Shell; keep iOS compatibility engine and setup intact.
from shutil import copyfile
manifest = "app/AndroidManifest.xml"
edit(manifest, "    <queries>\n", """    <queries>
        <intent>
            <action android:name="android.intent.action.MAIN" />
            <category android:name="android.intent.category.LAUNCHER" />
        </intent>
""")
launcher = """            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
            <!-- A long press on the app's icon: the settings. -->
            <meta-data android:name="android.app.shortcuts" android:resource="@xml/shortcuts" />"""
edit(manifest, launcher, "            <!-- V3 launches MainActivity explicitly from DARKEW Shell. -->")
edit(manifest, "        <!-- The settings, in a task of their own:", """        <activity
            android:name=".DarkewHomeActivity"
            android:exported="true"
            android:launchMode="singleTop"
            android:screenOrientation="portrait"
            android:enableOnBackInvokedCallback="false"
            android:windowSoftInputMode="adjustResize"
            android:theme="@android:style/Theme.Material.NoActionBar">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
            <meta-data android:name="android.app.shortcuts" android:resource="@xml/shortcuts" />
        </activity>
        <!-- The settings, in a task of their own:""")
copyfile(Path(__file__).with_name("DarkewHomeActivity.java"), ROOT/(prefix+"DarkewHomeActivity.java"))
edit(ss, "        // HyperOS-style category rows:", """        ui.button(body, "DARKEW Shell / Android", v -> {
            startActivity(new Intent(this, DarkewHomeActivity.class));
        });
        // HyperOS-style category rows:""")
print("DARKEW v3 native in-APK shell integrated; upstream iOS engine untouched")
