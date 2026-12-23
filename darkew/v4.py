#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Add a QEMU Android guest to the existing DARKEW Runtime."""
import sys, pathlib, zipfile, subprocess, tempfile
from pathlib import Path
ROOT=Path(sys.argv[2])
if sys.argv[1]=='prepare':
    manifest=ROOT/'app/AndroidManifest.xml'
    s=manifest.read_text()
    anchor='        <activity\n            android:name=".DarkewHomeActivity"'
    assert anchor in s
    s=s.replace(anchor,'''        <activity android:name=".DarkewAndroidVmActivity"
            android:exported="false" android:process=":androidvm"
            android:configChanges="orientation|screenSize|keyboardHidden"
            android:theme="@android:style/Theme.Material.NoActionBar" />
'''+anchor)
    manifest.write_text(s)
    p=ROOT/'app/src/dev/darkew/iosruntime'
    h=p/'DarkewHomeActivity.java'
    s=h.read_text()
    anchor='space(content,8);LinearLayout info=card(content);'
    assert anchor in s
    h.write_text(s.replace(anchor,'space(content,8);LinearLayout vm=card(content);line(vm,"Android VM",21,text,true);line(vm,"Настоящий Android-x86 · QEMU",14,muted,false);addButton(vm,"Запустить Android",true,()->startActivity(new Intent(this,DarkewAndroidVmActivity.class)));'+anchor).replace('DARKEW Shell · V3','DARKEW Runtime · V4.1'))
    (p/'DarkewAndroidVmActivity.java').write_text(r'''package dev.darkew.iosruntime;
// SPDX-License-Identifier: GPL-3.0-or-later
import android.app.*;
import android.content.*;
import android.graphics.*;
import android.net.Uri;
import android.os.*;
import android.view.*;
import android.widget.*;
import com.max2idea.android.qube.jni.*;
import java.io.*;
import java.net.*;
import java.security.*;
import java.util.*;

public class DarkewAndroidVmActivity extends Activity {
    private final Handler ui=new Handler(Looper.getMainLooper());
    private File home,iso,disk,bios; private TextView status;
    private Button download,importImage,live,install,boot;
    private boolean busy,loaded; private volatile boolean running;
    private Screen screen; private final VMExecutor executor=new VMExecutor();
    private static final String HASH="91cedb534ba095a0c9b3eceede4147967fd27beea9bba640776f787dc3555021";
    // Direct HTTPS file mirrors; the SourceForge HTML landing page is browser-only.
    private static final String ISO_PATH="/project/android-x86/Release%209.0/android-x86-9.0-r2.iso";
    private static final String BROWSER_URL="https://sourceforge.net/projects/android-x86/files/Release%209.0/android-x86-9.0-r2.iso/download";
    private static final String[] MIRRORS={
        "https://master.dl.sourceforge.net"+ISO_PATH,
        "https://netix.dl.sourceforge.net"+ISO_PATH,
        "https://deac-riga.dl.sourceforge.net"+ISO_PATH,
        "https://phoenixnap.dl.sourceforge.net"+ISO_PATH,
        "https://freefr.dl.sourceforge.net"+ISO_PATH,
        "https://downloads.sourceforge.net"+ISO_PATH
    };
    @Override public void onCreate(Bundle b){
        super.onCreate(b);home=new File(getFilesDir(),"androidvm");home.mkdirs();
        iso=new File(home,"android-x86-9.0-r2.iso");disk=new File(home,"android.raw");bios=new File(home,"bios");
        menu();
    }
    private int dp(float n){return (int)(n*getResources().getDisplayMetrics().density+.5f);}
    private Button btn(LinearLayout l,String title,Runnable r){Button b=new Button(this);b.setText(title);b.setAllCaps(false);l.addView(b,new LinearLayout.LayoutParams(-1,-2));b.setOnClickListener(v->r.run());return b;}
    private void label(LinearLayout l,String s,int size){TextView t=new TextView(this);t.setText(s);t.setTextSize(size);t.setTextColor(0xffeee9ff);t.setPadding(0,dp(6),0,dp(6));l.addView(t);}
    private void menu(){
        getWindow().clearFlags(WindowManager.LayoutParams.FLAG_FULLSCREEN);
        ScrollView scroll=new ScrollView(this);LinearLayout box=new LinearLayout(this);box.setOrientation(1);box.setPadding(dp(20),dp(24),dp(20),dp(24));box.setBackgroundColor(0xff111322);scroll.addView(box);setContentView(scroll);
        label(box,"DARKEW · Android VM",28);label(box,"Android-x86 9.0-r2 / QEMU 7.2.22",16);
        label(box,"Образ с официального сервера, 761 МБ. Настоящий гостевой Android, не имитация интерфейса. Два виртуальных ядра, 1,5 ГБ ОЗУ. Без root, прошивки и сети внутри гостя.",14);
        status=new TextView(this);status.setTextColor(0xffb8dddd);status.setPadding(0,dp(12),0,dp(12));box.addView(status);
        download=btn(box,"Скачать оригинальный ISO",()->fetch(null));
        btn(box,"Открыть загрузку в браузере",()->{try{startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(BROWSER_URL)));}catch(ActivityNotFoundException e){Toast.makeText(this,"Нет браузера",Toast.LENGTH_LONG).show();}});
        importImage=btn(box,"Импортировать скачанный ISO",()->{Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT);i.setType("*/*");i.addCategory(Intent.CATEGORY_OPENABLE);startActivityForResult(i,10);});
        live=btn(box,"Запуск Live Android",()->start(false,false));
        install=btn(box,"Запуск установщика / виртуальный диск",()->start(false,true));
        boot=btn(box,"Загрузка с виртуального диска",()->start(true,false));
        label(box,"Для постоянного хранения выбери Installation в меню Android-x86 и устанавливай только на виртуальный диск. Live-режим не сохраняет изменения. В гостевой системе доступны обычные настройки Android.",14);
        btn(box,"Назад",this::finish);
        controls();
    }
    private void controls(){
        if(status==null)return; boolean ready=iso.isFile()&&new File(home,"verified").isFile();
        status.setText(busy?"Работа с образом…":ready?"ISO проверен SHA-256 · готов": "ISO отсутствует. Сначала скачай или импортируй.");
        download.setEnabled(!busy);importImage.setEnabled(!busy);live.setEnabled(ready&&!busy);install.setEnabled(ready&&!busy);boot.setEnabled(disk.isFile()&&!busy);
    }
    @Override protected void onActivityResult(int req,int result,Intent data){super.onActivityResult(req,result,data);if(req==10&&result==RESULT_OK&&data!=null)fetch(data.getData());}
    private void info(String s){ui.post(()->{if(status!=null)status.setText(s);});}
    private void fetch(Uri src){
        if(busy||running)return;
        if(home.getUsableSpace()<1100L*1024*1024){Toast.makeText(this,"Нужно не менее 1,1 ГБ свободного места",Toast.LENGTH_LONG).show();return;}
        busy=true;controls();new Thread(()->{
            File tmp=new File(home,"download.part");
            try {
                if(src==null){
                    Exception last=null;
                    for(int i=0;i<MIRRORS.length;i++){
                        HttpURLConnection connection=null;
                        try{
                            String mirror=new URL(MIRRORS[i]).getHost();
                            info("Проверка зеркала "+(i+1)+"/"+MIRRORS.length+" · "+mirror);
                            connection=openIsoConnection(MIRRORS[i]);
                            try(InputStream input=connection.getInputStream()){copyAndVerify(input,tmp,connection.getContentLengthLong());}
                            last=null;break;
                        }catch(Exception e){
                            last=e;tmp.delete();info("Зеркало недоступно: "+message(e)+" · пробуем следующее");
                        }finally{if(connection!=null)connection.disconnect();}
                    }
                    if(last!=null)throw new IOException("Все зеркала недоступны. Открой загрузку в браузере и импортируй ISO. Последняя ошибка: "+message(last));
                }else{
                    info("Проверка выбранного файла…");
                    try(InputStream in=getContentResolver().openInputStream(src)){if(in==null)throw new IOException("Не удалось открыть выбранный файл");copyAndVerify(in,tmp,-1);}
                }
                // Do not remove a previously verified image until its replacement has passed the hash.
                new File(home,"verified").delete();
                if(!tmp.renameTo(iso))throw new IOException("Не удалось сохранить ISO");
                new File(home,"verified").createNewFile();
                ui.post(()->{busy=false;controls();});
            }catch(Exception e){tmp.delete();ui.post(()->{busy=false;controls();status.setText("Ошибка: "+message(e));});}
        },"iso-transfer").start();
    }
    private static String message(Exception e){return e.getMessage()!=null?e.getMessage():e.getClass().getSimpleName();}
    private static HttpURLConnection openIsoConnection(String source)throws IOException{
        URL url=new URL(source);
        for(int hops=0;hops<8;hops++){
            if(!"https".equalsIgnoreCase(url.getProtocol()))throw new IOException("Небезопасное перенаправление");
            HttpURLConnection c=(HttpURLConnection)url.openConnection();
            c.setInstanceFollowRedirects(false);c.setConnectTimeout(12000);c.setReadTimeout(35000);
            c.setRequestProperty("User-Agent","DARKEW-Runtime/4.1");
            c.setRequestProperty("Accept","application/octet-stream,application/x-iso9660-image,*/*");
            c.setRequestProperty("Accept-Encoding","identity");
            try{
                int code=c.getResponseCode();
                if(code==301||code==302||code==303||code==307||code==308){
                    String location=c.getHeaderField("Location");if(location==null)throw new IOException("Пустое перенаправление");
                    url=new URL(url,location);c.disconnect();continue;
                }
                if(code!=200)throw new IOException("HTTP "+code);
                String type=c.getContentType();
                if(type!=null&&(type.toLowerCase(Locale.ROOT).contains("text/html")||type.toLowerCase(Locale.ROOT).contains("application/xhtml")))throw new IOException("Сервер вернул веб-страницу вместо ISO");
                long size=c.getContentLengthLong();
                if(size>=0&&(size<700_000_000L||size>850L*1024*1024))throw new IOException("Размер ответа не соответствует ISO ("+size+" байт)");
                return c;
            }catch(IOException|RuntimeException e){c.disconnect();throw e;}
        }
        throw new IOException("Слишком много перенаправлений");
    }
    // ISO9660 volume descriptors start at sector 16. A real image has the CD001 identifier.
    static boolean hasIsoHeader(byte[] b,int length){
        for(int i=32768;i+6<length;i+=2048)
            if(b[i+1]=='C'&&b[i+2]=='D'&&b[i+3]=='0'&&b[i+4]=='0'&&b[i+5]=='1')return true;
        return false;
    }
    private void copyAndVerify(InputStream in,File tmp,long expected)throws Exception{
        byte[] prefix=new byte[65536];int count=0;
        while(count<prefix.length){int r=in.read(prefix,count,prefix.length-count);if(r<0)break;if(r>0)count+=r;}
        if(!hasIsoHeader(prefix,count))throw new IOException("Получен не ISO-образ (веб-страница или другой файл)");
        MessageDigest md=MessageDigest.getInstance("SHA-256");long n=count,next=0;md.update(prefix,0,count);
        try(OutputStream out=new BufferedOutputStream(new FileOutputStream(tmp))){
            out.write(prefix,0,count);
            byte[] b=new byte[256*1024];int r;
            while((r=in.read(b))!=-1){
                n+=r;if(n>850L*1024*1024)throw new IOException("Слишком большой файл");
                md.update(b,0,r);out.write(b,0,r);
                if(n>=next){info("Скачано "+n/1024/1024+" МиБ"+(expected>0?" / "+expected/1024/1024+" МиБ":""));next=n+4*1024*1024;}
            }
        }
        if(expected>=0&&n!=expected)throw new IOException("Загрузка прервалась: получено "+n+" из "+expected+" байт");
        StringBuilder hash=new StringBuilder();for(byte b:md.digest())hash.append(String.format(Locale.US,"%02x",b&255));
        if(!HASH.equals(hash.toString()))throw new IOException("SHA-256 не совпадает. Допускается только оригинальный android-x86-9.0-r2.iso");
    }
    private void unpack(String dir,File dest)throws IOException{
        String[] children=getAssets().list(dir);
        if(children!=null&&children.length>0){dest.mkdirs();for(String child:children)unpack(dir+"/"+child,new File(dest,child));return;}
        dest.getParentFile().mkdirs();try(InputStream in=getAssets().open(dir);OutputStream out=new FileOutputStream(dest)){byte[] b=new byte[65536];int n;while((n=in.read(b))!=-1)out.write(b,0,n);}
    }
    private void loadNative(){if(loaded)return;for(String s:new String[]{"compat-qube","compat-musl","glib-2.0","pixman-1"})System.loadLibrary(s);
        try{System.loadLibrary("epoxy");System.loadLibrary("virglrenderer");}catch(UnsatisfiedLinkError ignored){}
        System.loadLibrary("qube");System.loadLibrary("qemu-system-x86_64");loaded=true;}
    private void start(boolean fromDisk,boolean withDisk){
        if(running||busy)return;
        try{
            if(withDisk&&!disk.isFile()){if(home.getUsableSpace()<4L*1024*1024*1024)throw new IOException("Для виртуального диска нужно 4 ГБ свободно");try(RandomAccessFile f=new RandomAccessFile(disk,"rw")){f.setLength(4L*1024*1024*1024);}}
            if(!fromDisk&&(!iso.isFile()||!new File(home,"verified").isFile()))throw new IOException("Нет проверенного ISO");
            unpack("darkew_qemu_roms",bios);File theme=new File(home,"theme.img");unpack("darkew_guest/theme.img",theme);
            new File(bios,"var/tmp").mkdirs();loadNative();
            ArrayList<String> args=new ArrayList<>(Arrays.asList("libqemu-system-x86_64.so","-L",bios.getAbsolutePath(),"-machine","pc","-cpu","max","-accel","tcg,thread=multi","-smp","2","-m","1536","-display","qube-qge","-vga","std","-usb","-device","usb-tablet","-nic","none","-rtc","base=localtime","-no-reboot"));
            if(!fromDisk)Collections.addAll(args,"-cdrom",iso.getAbsolutePath(),"-boot","d");
            if(fromDisk||withDisk)Collections.addAll(args,"-drive","file="+disk.getAbsolutePath()+",format=raw,if=ide");
            Collections.addAll(args,"-drive","if=none,id=theme,file="+theme.getAbsolutePath()+",format=raw,readonly=on","-device","usb-storage,drive=theme");
            running=true;showVm();String lib=getApplicationInfo().nativeLibraryDir+"/libqemu-system-x86_64.so";
            new Thread(()->{String result;try{result=executor.start(home.getAbsolutePath()+"/",bios.getAbsolutePath()+"/","libqemu-system-x86_64.so",lib,args.toArray(new String[0]));}catch(Throwable t){result=t.toString();} final String msg=result;running=false;ui.post(()->{screen=null;menu();status.setText("QEMU завершён: "+msg);});},"qemu").start();
        }catch(Throwable e){running=false;status.setText("Запуск не удался: "+e);}
    }
    private void showVm(){
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON|WindowManager.LayoutParams.FLAG_FULLSCREEN);
        LinearLayout l=new LinearLayout(this);l.setOrientation(1);l.setBackgroundColor(Color.BLACK);screen=new Screen();l.addView(screen,new LinearLayout.LayoutParams(-1,0,1));
        HorizontalScrollView scroll=new HorizontalScrollView(this);LinearLayout bar=new LinearLayout(this);scroll.addView(bar);l.addView(scroll);
        key(bar,"↑",0xff52);key(bar,"↓",0xff54);key(bar,"←",0xff51);key(bar,"→",0xff53);key(bar,"Enter",0xff0d);key(bar,"Esc",0xff1b);key(bar,"⌫",0xff08);
        Button input=new Button(this);input.setText("Текст");bar.addView(input);input.setOnClickListener(v->{EditText field=new EditText(this);new AlertDialog.Builder(this).setTitle("Ввод в гостя (латиница)").setView(field).setPositiveButton("Отправить",(d,w)->{for(char ch:field.getText().toString().toCharArray())if(ch>=32&&ch<127)send(ch);}).setNegativeButton("Отмена",null).show();});
        Button stop=new Button(this);stop.setText("Стоп");bar.addView(stop);stop.setOnClickListener(v->confirmStop());setContentView(l);ui.post(frame);
    }
    private void key(LinearLayout b,String title,long k){Button u=new Button(this);u.setText(title);b.addView(u);u.setOnClickListener(v->send(k));}
    private void send(long k){if(running){try{QubeInput.nativeSendKeyEvent(k,true);QubeInput.nativeSendKeyEvent(k,false);}catch(Throwable ignored){}}}
    private final Runnable frame=new Runnable(){public void run(){if(!running||screen==null)return;try{screen.updateFrame();}catch(Throwable ignored){}ui.postDelayed(this,33);}};
    private class Screen extends View{
        Bitmap bm;RectF dest=new RectF();Paint paint=new Paint(Paint.FILTER_BITMAP_FLAG);
        Screen(){super(DarkewAndroidVmActivity.this);setFocusable(true);}
        void updateFrame(){int w=QubeGfx.nativeGetWidth(),h=QubeGfx.nativeGetHeight();if(w<=0||h<=0||w>4096||h>4096)return;if(bm==null||bm.getWidth()!=w||bm.getHeight()!=h)bm=Bitmap.createBitmap(w,h,Bitmap.Config.ARGB_8888);QubeGfx.nativeCopyFrame(bm);invalidate();}
        @Override protected void onDraw(Canvas c){super.onDraw(c);c.drawColor(Color.BLACK);if(bm==null){paint.setColor(Color.WHITE);paint.setTextSize(dp(15));c.drawText("QEMU: ожидание видеосигнала…",dp(14),dp(40),paint);return;}float scale=Math.min((float)getWidth()/bm.getWidth(),(float)getHeight()/bm.getHeight());float w=bm.getWidth()*scale,h=bm.getHeight()*scale;dest.set((getWidth()-w)/2,(getHeight()-h)/2,(getWidth()+w)/2,(getHeight()+h)/2);c.drawBitmap(bm,null,dest,paint);}
        @Override public boolean onTouchEvent(android.view.MotionEvent e){if(!running||bm==null||dest.width()<=0)return true;int a=e.getActionMasked();if(a!=MotionEvent.ACTION_DOWN&&a!=MotionEvent.ACTION_MOVE&&a!=MotionEvent.ACTION_UP&&a!=MotionEvent.ACTION_CANCEL)return true;
            int x=(int)Math.max(0,Math.min(bm.getWidth()-1,(e.getX()-dest.left)*bm.getWidth()/dest.width()));int y=(int)Math.max(0,Math.min(bm.getHeight()-1,(e.getY()-dest.top)*bm.getHeight()/dest.height()));QubeInput.nativeSendPointerEvent(x,y,(a==MotionEvent.ACTION_UP||a==MotionEvent.ACTION_CANCEL)?0:1,bm.getWidth(),bm.getHeight());return true;}
    }
    private void confirmStop(){new AlertDialog.Builder(this).setTitle("Остановить виртуальную машину?").setMessage("Сначала заверши работу Android, если сохраняешь данные на виртуальном диске. Принудительное выключение может повредить гостевые данные.").setNegativeButton("Отмена",null).setPositiveButton("Выключить",(d,w)->{running=false;ui.removeCallbacks(frame);finish();android.os.Process.killProcess(android.os.Process.myPid());}).show();}
    @Override public void onBackPressed(){if(running)confirmStop();else super.onBackPressed();}
}
''')
    j=ROOT/'app/src/com/max2idea/android/qube/jni';j.mkdir(parents=True,exist_ok=True)
    (j/'VMExecutor.java').write_text('''package com.max2idea.android.qube.jni;
public final class VMExecutor {
 public native String start(String storage_dir,String base_dir,String lib_filename,String lib_path,Object[] params);
 public native String stop(int restart);
 public native void nativeRefreshScreen(int value);
 public int get_fd(String path){ return -1; }
 public int close_fd(int fd){ try{android.os.ParcelFileDescriptor.adoptFd(fd).close();return 0;}catch(Exception e){return -1;} }
}
''')
    (j/'QubeGfx.java').write_text('''package com.max2idea.android.qube.jni;
public final class QubeGfx {
 public static native int nativeGetWidth();
 public static native int nativeGetHeight();
 public static native int nativeCopyFrame(android.graphics.Bitmap bitmap);
 public static native void nativeSetRefreshRate(int hz);
}
''')
    (j/'QubeInput.java').write_text('''package com.max2idea.android.qube.jni;
public final class QubeInput {
 public static native void nativeSendKeyEvent(long keysym, boolean down);
 public static native void nativeSendPointerEvent(int x,int y,int mask,int w,int h);
 public static native boolean nativeSetKeyboardLayout(String layout);
 public static native void nativeSendPointerEventRel(int x,int y,int mask);
}
''')
elif sys.argv[1]=='pack':
    target=ROOT
    original=Path(sys.argv[3])
    biosdir=Path(sys.argv[4])
    theme=Path(sys.argv[5])
    with zipfile.ZipFile(original) as src,zipfile.ZipFile(target,'a',compression=zipfile.ZIP_DEFLATED) as dst:
        existing=set(dst.namelist())
        for item in src.infolist():
            n=item.filename
            if item.is_dir():continue
            if n.startswith('lib/arm64-v8a/'):
                if 'libqemu-system-' in n and not n.endswith('libqemu-system-x86_64.so'):continue
                if n in existing:
                    if dst.read(n)!=src.read(n):raise RuntimeError('Native library collision: '+n)
                    continue
                dst.writestr(item,src.read(item));existing.add(n)
            elif n.startswith('assets/roms/'):
                new='assets/darkew_qemu_roms/'+n[len('assets/roms/'):]
                dst.writestr(new,src.read(item));existing.add(new)
            elif n.startswith('assets/') and any(x in n.lower() for x in ('license','copying','notice')):
                dst.writestr('assets/DARKEW-QUBE/'+n[7:],src.read(item))
        for d in [biosdir]:
            for f in d.rglob('*'):
                if not f.is_file():continue
                n='assets/darkew_qemu_roms/'+str(f.relative_to(d))
                if n not in existing:dst.write(f,n);existing.add(n)
        for n in ['libqemu-system-x86_64.so','libqube.so','libcompat-qube.so','libcompat-musl.so','libglib-2.0.so','libpixman-1.so']:
            assert 'lib/arm64-v8a/'+n in existing,n
        assert 'assets/darkew_qemu_roms/bios-256k.bin' in existing or 'assets/darkew_qemu_roms/bios.bin' in existing
        dst.write(theme,'assets/darkew_guest/theme.img')
        dst.writestr('assets/DARKEW-QUBE-NOTICE.txt','QubeVM 7.1.8 / QEMU 7.2.22; Copyright Max Kastanas and Rhn, GPL-3.0 and component licenses. Corresponding source and build instructions: https://github.com/rhn-1k/QubeVM/tree/7.1.8\nAndroid-x86 from its official download mirror; not redistributed here. BIOS and firmware from Debian/Ubuntu packages; see accompanying copyright notices.\n')
        for pkg in ('seabios','qemu-system-data','ipxe-qemu'):
            p=Path('/usr/share/doc')/pkg/'copyright'
            if p.is_file():dst.write(p,'assets/DARKEW-QUBE/'+pkg+'-copyright')
        license=Path('/usr/share/common-licenses/GPL-3')
        if license.is_file():dst.write(license,'assets/DARKEW-QUBE/GPL-3')
