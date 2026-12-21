#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
KIT="$(cd "$(dirname "$0")" && pwd)"
TARGET="$(realpath "$1")"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
curl --fail --location --retry 3 'https://github.com/rhn-1k/QubeVM/releases/download/7.1.8/qube-q7.2.22-android-arm64-v8a-release.apk' -o "$TMP/qube.apk"
echo "9cf077508ff7552f853ae81e4d7d08caff3641c4a0f66b379239ff6da8f89685  $TMP/qube.apk" | sha256sum -c -
# Use actual open-source SeaBIOS / VGA BIOS and QEMU data where upstream APK does not supply them.
sudo apt-get update -qq
sudo apt-get install -y --no-install-recommends seabios qemu-system-data mtools dosfstools ipxe-qemu
mkdir -p "$TMP/bios"
for path in /usr/share/seabios /usr/share/qemu /usr/share/ipxe/qemu; do
  if [ -d "$path" ]; then cp -aL "$path"/. "$TMP/bios"/; fi
done
# Native Android guest theme app, installed INSIDE the guest, not on the host.
mkdir -p "$TMP/guest/src/dev/darkew/guest" "$TMP/guest/classes" "$TMP/guest/dex"
cat > "$TMP/guest/AndroidManifest.xml" <<'XML'
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="dev.darkew.guest" android:versionCode="1" android:versionName="1.0">
<uses-sdk android:minSdkVersion="23" android:targetSdkVersion="28"/>
<uses-permission android:name="android.permission.SET_WALLPAPER"/>
<application android:label="DARKEW Guest Theme" android:theme="@android:style/Theme.Material.NoActionBar">
<activity android:name=".ThemeActivity" android:exported="true"><intent-filter><action android:name="android.intent.action.MAIN"/><category android:name="android.intent.category.LAUNCHER"/></intent-filter></activity>
</application>
</manifest>
XML
cat > "$TMP/guest/src/dev/darkew/guest/ThemeActivity.java" <<'JAVA'
package dev.darkew.guest;
// SPDX-License-Identifier: GPL-3.0-or-later
import android.app.*;
import android.os.*;
import android.graphics.*;
import android.content.*;
import android.provider.Settings;
import android.view.*;
import android.widget.*;
public final class ThemeActivity extends Activity {
    private Bitmap artwork(){
        Bitmap b=Bitmap.createBitmap(1080,1920,Bitmap.Config.ARGB_8888);
        Canvas c=new Canvas(b);Paint p=new Paint(3);
        p.setShader(new LinearGradient(0,0,1080,1920,new int[]{0xff0b1424,0xff283350,0xff100c20},null,Shader.TileMode.CLAMP));c.drawPaint(p);
        for(int j=0;j<5;j++){p.setShader(new RadialGradient(160+j*220,400+j*270,550,new int[]{0x805f9ed0,0x405754bc,0x00302855},null,Shader.TileMode.CLAMP));c.drawCircle(160+j*220,400+j*270,550,p);}
        p.setShader(null);p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(2);p.setColor(0x446ad8e3);
        for(int i=0;i<12;i++){Path path=new Path();path.moveTo(-80,850+i*22);path.cubicTo(380,-180+i*34,720,1850+i*18,1200,650+i*22);c.drawPath(path,p);}
        return b;
    }
    @Override public void onCreate(Bundle state){super.onCreate(state);LinearLayout l=new LinearLayout(this);l.setOrientation(1);l.setPadding(24,24,24,24);l.setBackgroundColor(0xff111a2c);
        TextView title=new TextView(this);title.setText("DARKEW · Glass Aurora");title.setTextSize(24);title.setTextColor(-1);l.addView(title);
        ImageView preview=new ImageView(this);Bitmap b=artwork();preview.setImageBitmap(b);preview.setScaleType(ImageView.ScaleType.CENTER_CROP);l.addView(preview,new LinearLayout.LayoutParams(-1,0,1));
        Button apply=new Button(this);apply.setText("Установить системные обои");l.addView(apply);apply.setOnClickListener(v->{try{WallpaperManager.getInstance(this).setBitmap(b);Toast.makeText(this,"Обои гостевого Android изменены",Toast.LENGTH_SHORT).show();}catch(Exception e){Toast.makeText(this,e.toString(),Toast.LENGTH_LONG).show();}});
        Button settings=new Button(this);settings.setText("Настройки гостевого Android");l.addView(settings);settings.setOnClickListener(v->startActivity(new Intent(Settings.ACTION_SETTINGS)));setContentView(l);
    }
}
JAVA
BT="$ANDROID_HOME/build-tools/$(ls "$ANDROID_HOME/build-tools" | sort -V | tail -1)"
JAR="$(find "$ANDROID_HOME/platforms" -name android.jar | sort -V | tail -1)"
"$BT/aapt2" link -I "$JAR" --manifest "$TMP/guest/AndroidManifest.xml" -o "$TMP/guest/unsigned.apk"
javac --release 8 -cp "$JAR" -d "$TMP/guest/classes" "$TMP/guest/src/dev/darkew/guest/ThemeActivity.java"
"$BT/d8" --min-api 23 --lib "$JAR" --output "$TMP/guest/dex" $(find "$TMP/guest/classes" -name '*.class')
(cd "$TMP/guest/dex" && zip -q "$TMP/guest/unsigned.apk" classes.dex)
"$BT/zipalign" -f 4 "$TMP/guest/unsigned.apk" "$TMP/guest/aligned.apk"
keytool -genkeypair -keystore "$TMP/guest.jks" -storepass android -keypass android -alias theme -keyalg RSA -keysize 2048 -validity 10000 -dname 'CN=DARKEW Guest Theme'
"$BT/apksigner" sign --ks "$TMP/guest.jks" --ks-pass pass:android --key-pass pass:android --out "$TMP/guest/DARKEW-Guest-Theme.apk" "$TMP/guest/aligned.apk"
"$BT/apksigner" verify "$TMP/guest/DARKEW-Guest-Theme.apk"
truncate -s 16M "$TMP/theme.img"
mkfs.vfat -n DARKEW "$TMP/theme.img"
mcopy -i "$TMP/theme.img" "$TMP/guest/DARKEW-Guest-Theme.apk" ::/
printf 'Open this APK in the Android-x86 guest file manager. Install inside the guest and press Apply Wallpaper. The original ISO is not modified.\n' > "$TMP/README.txt"
mcopy -i "$TMP/theme.img" "$TMP/README.txt" ::/
python3 "$KIT/v4.py" pack "$TARGET" "$TMP/qube.apk" "$TMP/bios" "$TMP/theme.img"
if [ -n "${2:-}" ]; then mkdir -p "$2"; cp "$TMP/guest/DARKEW-Guest-Theme.apk" "$2/"; fi
