// SPDX-License-Identifier: GPL-3.0-or-later
package dev.darkew.iosruntime;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.*;
import android.content.pm.*;
import android.content.res.ColorStateList;
import android.graphics.*;
import android.graphics.drawable.*;
import android.media.AudioManager;
import android.net.Uri;
import android.os.*;
import android.provider.OpenableColumns;
import android.provider.Settings;
import android.text.*;
import android.view.*;
import android.webkit.*;
import android.widget.*;
import java.io.*;
import java.text.SimpleDateFormat;
import java.util.*;

public final class DarkewHomeActivity extends Activity {
    private static final int PICK_FILE=701, PICK_PHOTO=702, EXPORT_FILE=703;
    private final Handler handler=new Handler(Looper.getMainLooper());
    private android.content.SharedPreferences prefs;
    private FrameLayout root, shade;
    private LinearLayout main, content;
    private Wallpaper wallpaper;
    private TextView status, clock, date, batteryWidget;
    private String page="home", exportName="", calcValue="0", pendingOp="";
    private double calcLeft=0;
    private boolean calcFresh=true;
    private int selectedMode=120, accent=0xffceb9ff;
    private WebView browser;
    private final ArrayList<String> events=new ArrayList<>();
    private final Runnable ticker=new Runnable(){public void run(){updateClock();handler.postDelayed(this,1000);}};
    private final int text=0xfffaf6ff, muted=0xffd5c9e9;
    @Override public void onCreate(Bundle b){
        super.onCreate(b);
        prefs=getSharedPreferences("darkew_shell_v3", MODE_PRIVATE);
        selectedMode=prefs.getInt("refresh",120);
        applyRefresh();
        getWindow().setStatusBarColor(Color.TRANSPARENT);
        getWindow().setNavigationBarColor(0xff111021);
        getWindow().setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);
        if(Build.VERSION.SDK_INT>=29)getWindow().setNavigationBarContrastEnforced(false);
        getWindow().getDecorView().setSystemUiVisibility(0);
        home();
    }
    @Override protected void onResume(){super.onResume();handler.removeCallbacks(ticker);ticker.run();}
    @Override protected void onPause(){handler.removeCallbacks(ticker);super.onPause();}
    @Override protected void onDestroy(){handler.removeCallbacksAndMessages(null);destroyBrowser();super.onDestroy();}
    private int d(float x){return Math.round(x*getResources().getDisplayMetrics().density);}
    private LinearLayout.LayoutParams lp(int w,int h){return new LinearLayout.LayoutParams(w<0?w:d(w),h<0?h:d(h));}
    private LinearLayout vertical(){LinearLayout a=new LinearLayout(this);a.setOrientation(LinearLayout.VERTICAL);return a;}
    private LinearLayout horizontal(){LinearLayout a=new LinearLayout(this);a.setOrientation(LinearLayout.HORIZONTAL);a.setGravity(Gravity.CENTER_VERTICAL);return a;}
    private TextView txt(String s,int sp,int color,boolean bold){TextView t=new TextView(this);t.setText(s);t.setTextSize(sp);t.setTextColor(color);t.setFontFeatureSettings("tnum");t.setTypeface(Typeface.create("sans-serif"+(bold?"-medium":""),Typeface.NORMAL));return t;}
    private GradientDrawable glass(int a,int b,int radius){GradientDrawable g=new GradientDrawable(GradientDrawable.Orientation.TL_BR,new int[]{a,b});g.setCornerRadius(d(radius));g.setStroke(d(1),0x46ffffff);return g;}
    private void panel(View v){v.setBackground(glass(0x41f0dcff,0x1e9684cb,23));}
    private void space(LinearLayout l,int h){l.addView(new View(this),lp(1,h));}
    private void line(LinearLayout l,String s,int sp,int color,boolean bold){l.addView(txt(s,sp,color,bold),lp(-1,-2));}
    private TextView button(String title,boolean primary,Runnable action){
        TextView t=txt(title,15,primary?0xff25153e:text,true);t.setGravity(Gravity.CENTER);t.setMinHeight(d(49));t.setPadding(d(14),d(10),d(14),d(10));
        GradientDrawable bg=primary?glass(0xffeadbff,0xffb9a3f0,18):glass(0x36dfceff,0x15715fa8,18);
        t.setBackground(new RippleDrawable(ColorStateList.valueOf(0x38ffffff),bg,null));t.setClickable(true);t.setFocusable(true);t.setOnClickListener(v->action.run());return t;
    }
    private void addButton(LinearLayout l,String title,boolean primary,Runnable r){l.addView(button(title,primary,r),lp(-1,-2));space(l,9);}
    private LinearLayout card(LinearLayout host){LinearLayout c=vertical();c.setPadding(d(18),d(17),d(18),d(17));panel(c);LinearLayout.LayoutParams p=lp(-1,-2);p.bottomMargin=d(12);host.addView(c,p);return c;}
    private void destroyBrowser(){if(browser!=null){try{browser.stopLoading();browser.destroy();}catch(Exception ignored){}browser=null;}}
    private void base(String p,String title,boolean home){
        destroyBrowser();page=p;shade=null;status=clock=date=batteryWidget=null;
        root=new FrameLayout(this);root.setBackgroundColor(0xff141023);
        wallpaper=new Wallpaper();root.addView(wallpaper,new FrameLayout.LayoutParams(-1,-1));
        main=vertical();main.setPadding(d(18),d(9),d(18),d(10));root.addView(main,new FrameLayout.LayoutParams(-1,-1));
        main.setOnApplyWindowInsetsListener((v,insets)->{
            if(Build.VERSION.SDK_INT>=30){Insets sys=insets.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout()|WindowInsets.Type.ime());v.setPadding(d(18)+sys.left,d(8)+sys.top,d(18)+sys.right,d(8)+sys.bottom);}
            else v.setPadding(d(18),d(8)+insets.getSystemWindowInsetTop(),d(18),d(8)+insets.getSystemWindowInsetBottom());
            return insets;
        });setContentView(root);root.requestApplyInsets();
        LinearLayout top=horizontal();status=txt("",13,text,true);top.addView(status,new LinearLayout.LayoutParams(0,d(42),1));status.setGravity(Gravity.CENTER_VERTICAL);
        TextView quick=button("◈  Центр",false,this::openShade);top.addView(quick,lp(-2,40));main.addView(top,lp(-1,-2));
        top.setOnTouchListener(new View.OnTouchListener(){float y;public boolean onTouch(View v,android.view.MotionEvent e){if(e.getActionMasked()==MotionEvent.ACTION_DOWN){y=e.getY();return true;}if(e.getActionMasked()==MotionEvent.ACTION_UP){if(e.getY()-y>d(18))openShade();return true;}return true;}});
        space(main,10);
        if(!home){LinearLayout head=horizontal();TextView back=button("‹",false,this::home);back.setContentDescription("На главный экран");head.addView(back,lp(48,48));TextView h=txt(title,25,text,true);h.setPadding(d(12),0,0,0);head.addView(h,new LinearLayout.LayoutParams(0,-2,1));main.addView(head,lp(-1,-2));space(main,12);}
        ScrollView scroll=new ScrollView(this);scroll.setFillViewport(false);scroll.setClipToPadding(false);scroll.setVerticalScrollBarEnabled(false);
        content=vertical();scroll.addView(content,new ScrollView.LayoutParams(-1,-2));main.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        if(home){LinearLayout dock=horizontal();dock.setPadding(d(8),d(8),d(8),d(8));panel(dock);tileDock(dock,"◈","Программы",this::apps);tileDock(dock,"✎","Заметки",this::notes);tileDock(dock,"▣","Настройки",this::settings);main.addView(dock,lp(-1,-2));}
        updateClock();
    }
    private void tileDock(LinearLayout l,String icon,String title,Runnable r){LinearLayout v=vertical();v.setGravity(Gravity.CENTER);TextView i=txt(icon,24,accent,true);i.setGravity(Gravity.CENTER);v.addView(i,lp(-1,-2));TextView t=txt(title,11,text,true);t.setGravity(Gravity.CENTER);v.addView(t,lp(-1,-2));v.setPadding(d(4),d(8),d(4),d(8));v.setClickable(true);v.setFocusable(true);v.setContentDescription(title);v.setOnClickListener(x->r.run());l.addView(v,new LinearLayout.LayoutParams(0,-2,1));}
    private void updateClock(){Date now=new Date();String tm=new SimpleDateFormat("HH:mm",Locale.getDefault()).format(now);int bat=battery();
        if(status!=null)status.setText(tm+"   •   "+bat+"%");
        if(clock!=null)clock.setText(tm);
        if(date!=null)date.setText(new SimpleDateFormat("EEEE, d MMMM",new Locale("ru","RU")).format(now));
        if(batteryWidget!=null)batteryWidget.setText(bat+"%");
    }
    private int battery(){Intent i=registerReceiver(null,new IntentFilter(Intent.ACTION_BATTERY_CHANGED));if(i==null)return 0;int level=i.getIntExtra(BatteryManager.EXTRA_LEVEL,0),scale=i.getIntExtra(BatteryManager.EXTRA_SCALE,100);return scale>0?Math.round(level*100f/scale):0;}
    private void home(){
        base("home","",true);
        line(content,"DARKEW",15,accent,true);clock=txt("",58,text,false);clock.setLetterSpacing(-.065f);content.addView(clock,lp(-1,-2));date=txt("",15,muted,false);content.addView(date,lp(-1,-2));space(content,17);
        if(prefs.getBoolean("widgets",true)){LinearLayout row=horizontal();LinearLayout a=vertical(),b=vertical();a.setPadding(d(16),d(13),d(16),d(14));b.setPadding(d(16),d(13),d(16),d(14));panel(a);panel(b);line(a,"Аккумулятор",13,muted,true);batteryWidget=txt("",30,text,true);a.addView(batteryWidget);line(b,"Экран",13,muted,true);line(b,selectedMode+" Гц",30,text,true);LinearLayout.LayoutParams pa=new LinearLayout.LayoutParams(0,-2,1);pa.rightMargin=d(10);row.addView(a,pa);row.addView(b,new LinearLayout.LayoutParams(0,-2,1));content.addView(row,lp(-1,-2));space(content,15);}
        line(content,"Приложения",17,text,true);space(content,9);
        LinearLayout r=horizontal();tile(r,"✎","Заметки",0xffd398f1,this::notes);tile(r,"＋","Калькулятор",0xffa69eff,this::calculator);tile(r,"▤","Файлы",0xffa7d3ff,this::files);content.addView(r,lp(-1,-2));
        r=horizontal();tile(r,"◫","Галерея",0xffe8b7d9,this::gallery);tile(r,"◎","Браузер",0xff8de5df,this::web);tile(r,"◴","Часы",0xffffce93,this::clockApp);content.addView(r,lp(-1,-2));
        r=horizontal();tile(r,"▣","Настройки",0xffcbbaff,this::settings);tile(r,"◈","Программы",0xffa6bfff,this::apps);tile(r,"◇","iOS Runtime",0xffdeb7ff,this::ios);content.addView(r,lp(-1,-2));
        space(content,8);LinearLayout info=card(content);line(info,"DARKEW Shell · V3",16,text,true);line(info,"Локальная среда Android. Прошивка и root не нужны.",13,muted,false);updateClock();
    }
    private void tile(LinearLayout row,String icon,String label,int tone,Runnable action){
        LinearLayout box=vertical();box.setGravity(Gravity.CENTER);box.setPadding(d(4),d(9),d(4),d(9));TextView glyph=txt(icon,30,0xff1f1934,true);glyph.setGravity(Gravity.CENTER);glyph.setBackground(glass(tone,blend(tone,0xff67549e,.36f),22));box.addView(glyph,lp(58,58));space(box,6);TextView name=txt(label,12,text,true);name.setGravity(Gravity.CENTER);name.setMaxLines(2);box.addView(name,lp(-1,-2));box.setFocusable(true);box.setClickable(true);box.setContentDescription(label);box.setOnClickListener(v->{v.animate().scaleX(.91f).scaleY(.91f).setDuration(75).withEndAction(()->{v.animate().scaleX(1).scaleY(1).setDuration(110).start();action.run();}).start();});row.addView(box,new LinearLayout.LayoutParams(0,d(105),1));
    }
    private int blend(int a,int b,float f){return Color.rgb((int)(Color.red(a)*(1-f)+Color.red(b)*f),(int)(Color.green(a)*(1-f)+Color.green(b)*f),(int)(Color.blue(a)*(1-f)+Color.blue(b)*f));}
    private void toast(String s){Toast.makeText(this,s,Toast.LENGTH_SHORT).show();}
    private void event(String s){events.add(0,new SimpleDateFormat("HH:mm",Locale.getDefault()).format(new Date())+"   "+s);while(events.size()>10)events.remove(events.size()-1);}
    private void ios(){event("Открыт оригинальный режим iOS");Intent i=new Intent(this,MainActivity.class);startActivity(i);}
    private void openShade(){
        if(shade!=null)return;
        if(Build.VERSION.SDK_INT>=31){wallpaper.setRenderEffect(RenderEffect.createBlurEffect(d(24),d(24),Shader.TileMode.CLAMP));main.setRenderEffect(RenderEffect.createBlurEffect(d(14),d(14),Shader.TileMode.CLAMP));}
        shade=new FrameLayout(this);shade.setBackgroundColor(0xb31b132b);root.addView(shade,new FrameLayout.LayoutParams(-1,-1));shade.setOnClickListener(v->closeShade());
        ScrollView sc=new ScrollView(this);sc.setFillViewport(true);LinearLayout p=vertical();p.setPadding(d(20),d(42),d(20),d(28));sc.addView(p,new ScrollView.LayoutParams(-1,-2));shade.addView(sc,new FrameLayout.LayoutParams(-1,-1));
        line(p,"Центр управления",28,text,true);space(p,6);line(p,"Управление интерфейсом и Android",14,muted,false);space(p,18);
        LinearLayout controls=card(p);LinearLayout r=horizontal();r.addView(button("Wi-Fi",false,()->launchSettings(Settings.Panel.ACTION_WIFI)),new LinearLayout.LayoutParams(0,-2,1));View gap=new View(this);r.addView(gap,lp(8,1));r.addView(button("Bluetooth",false,()->launchSettings(Settings.ACTION_BLUETOOTH_SETTINGS)),new LinearLayout.LayoutParams(0,-2,1));controls.addView(r,lp(-1,-2));space(controls,10);
        addButton(controls,"Интернет и мобильная сеть",false,()->launchSettings(Settings.Panel.ACTION_INTERNET_CONNECTIVITY));
        line(controls,"Яркость окна",14,text,true);SeekBar brightness=new SeekBar(this);brightness.setMax(100);float cur=getWindow().getAttributes().screenBrightness;brightness.setProgress(cur<0?60:Math.round(cur*100));controls.addView(brightness,lp(-1,-2));brightness.setOnSeekBarChangeListener(seek(n->{WindowManager.LayoutParams a=getWindow().getAttributes();a.screenBrightness=Math.max(.03f,n/100f);getWindow().setAttributes(a);}));
        AudioManager am=(AudioManager)getSystemService(AUDIO_SERVICE);line(controls,"Громкость мультимедиа",14,text,true);SeekBar vol=new SeekBar(this);if(am!=null){vol.setMax(am.getStreamMaxVolume(AudioManager.STREAM_MUSIC));vol.setProgress(am.getStreamVolume(AudioManager.STREAM_MUSIC));vol.setOnSeekBarChangeListener(seek(n->{try{am.setStreamVolume(AudioManager.STREAM_MUSIC,n,0);}catch(Exception ignored){}}));}controls.addView(vol,lp(-1,-2));
        LinearLayout notification=card(p);line(notification,"События DARKEW",17,text,true);space(notification,8);if(events.isEmpty())line(notification,"Новых событий нет",14,muted,false);else for(String e:events){line(notification,e,14,text,false);space(notification,6);}
        addButton(p,"Закрыть",true,this::closeShade);shade.setAlpha(0);shade.animate().alpha(1).setDuration(170).start();
    }
    private interface IntAction{void run(int i);}
    private SeekBar.OnSeekBarChangeListener seek(IntAction a){return new SeekBar.OnSeekBarChangeListener(){public void onProgressChanged(SeekBar s,int n,boolean user){if(user)a.run(n);}public void onStartTrackingTouch(SeekBar s){}public void onStopTrackingTouch(SeekBar s){}};}
    private void closeShade(){if(shade!=null){root.removeView(shade);shade=null;}if(Build.VERSION.SDK_INT>=31){wallpaper.setRenderEffect(null);main.setRenderEffect(null);}}
    private void launchSettings(String action){closeShade();try{startActivity(new Intent(action));}catch(Exception e){try{startActivity(new Intent(Settings.ACTION_SETTINGS));}catch(Exception ignored){toast("Настройки Android недоступны");}}}
    private void settings(){base("settings","Настройки",false);
        LinearLayout c=card(content);line(c,"Внешний вид",19,text,true);space(c,11);addButton(c,"Обои: "+(prefs.getInt("wall",0)==0?"Аметист":prefs.getInt("wall",0)==1?"Туман":"Полярная ночь"),false,()->new AlertDialog.Builder(this).setTitle("Выбери обои").setSingleChoiceItems(new String[]{"Аметист","Туман","Полярная ночь"},prefs.getInt("wall",0),(dialog,n)->{prefs.edit().putInt("wall",n).apply();dialog.dismiss();settings();}).setNegativeButton("Отмена",null).show());
        Switch sw=new Switch(this);sw.setText("Виджеты на главном экране");sw.setTextColor(text);sw.setChecked(prefs.getBoolean("widgets",true));sw.setOnCheckedChangeListener((b,on)->prefs.edit().putBoolean("widgets",on).apply());c.addView(sw,lp(-1,-2));
        c=card(content);line(c,"Экран и производительность",19,text,true);space(c,4);line(c,"Запрошено "+selectedMode+" Гц · фактически "+Math.round(getWindowManager().getDefaultDisplay().getRefreshRate())+" Гц",14,muted,false);space(c,10);for(int n:new int[]{60,90,120})addButton(c,n+" Гц"+(selectedMode==n?"  ✓":""),selectedMode==n,()->{selectedMode=n;prefs.edit().putInt("refresh",n).apply();applyRefresh();settings();});
        c=card(content);line(c,"Система Android",19,text,true);line(c,"Модель: "+Build.MODEL+" · Android "+Build.VERSION.RELEASE,14,muted,false);space(c,9);addButton(c,"Настройки телефона",false,()->launchSettings(Settings.ACTION_SETTINGS));addButton(c,"Настройки iOS Runtime",false,()->startActivity(new Intent(this,SettingsActivity.class)));addButton(c,"Оригинальный режим iOS",false,this::ios);
        c=card(content);line(c,"Об этой версии",18,text,true);line(c,"Нативная оболочка внутри APK, не отдельное ядро Android. Лицензии и движок iDroid сохранены. Графика оболочки — Android HWUI; iOS использует отдельный Vulkan/PanVK.",14,muted,false);
    }
    private void applyRefresh(){try{Display display=getWindowManager().getDefaultDisplay();Display.Mode cur=display.getMode(),best=null;for(Display.Mode m:display.getSupportedModes())if(m.getPhysicalWidth()==cur.getPhysicalWidth()&&m.getPhysicalHeight()==cur.getPhysicalHeight()&&m.getRefreshRate()<=selectedMode+1&&(best==null||m.getRefreshRate()>best.getRefreshRate()))best=m;
        WindowManager.LayoutParams a=getWindow().getAttributes();if(best!=null){a.preferredDisplayModeId=best.getModeId();a.preferredRefreshRate=best.getRefreshRate();}else {a.preferredDisplayModeId=0;a.preferredRefreshRate=selectedMode;}getWindow().setAttributes(a);}catch(Exception ignored){}}
    private void notes(){base("notes","Заметки",false);LinearLayout c=card(content);line(c,"Личная заметка",16,text,true);space(c,8);EditText edit=field("Напиши что-нибудь…");edit.setGravity(Gravity.TOP|Gravity.START);edit.setMinLines(8);edit.setInputType(android.text.InputType.TYPE_CLASS_TEXT|android.text.InputType.TYPE_TEXT_FLAG_MULTI_LINE|android.text.InputType.TYPE_TEXT_FLAG_CAP_SENTENCES);edit.setText(prefs.getString("note",""));c.addView(edit,lp(-1,230));edit.addTextChangedListener(new TextWatcher(){public void beforeTextChanged(CharSequence s,int start,int count,int after){}public void onTextChanged(CharSequence s,int start,int before,int count){prefs.edit().putString("note",s.toString()).apply();}public void afterTextChanged(Editable e){}});space(c,10);line(c,"Сохраняется только в данных DARKEW Runtime.",13,muted,false);}
    private EditText field(String hint){EditText e=new EditText(this);e.setTextColor(text);e.setHintTextColor(0xffb4a5c6);e.setTextSize(16);e.setHint(hint);e.setPadding(d(14),d(12),d(14),d(12));e.setBackground(glass(0x40221b39,0x6b20182e,15));return e;}
    private void calculator(){base("calc","Калькулятор",false);LinearLayout c=card(content);TextView display=txt(calcValue,44,text,true);display.setGravity(Gravity.END);display.setSingleLine(true);display.setEllipsize(TextUtils.TruncateAt.START);c.addView(display,lp(-1,80));String[][] keys={{"C","±","%","÷"},{"7","8","9","×"},{"4","5","6","−"},{"1","2","3","+"},{"⌫","0",".","="}};for(String[] ar:keys){LinearLayout r=horizontal();for(String k:ar){TextView b=button(k,"÷×−+=".contains(k),()->{calc(k);display.setText(calcValue);});LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(0,d(59),1);p.setMargins(d(3),d(3),d(3),d(3));r.addView(b,p);}c.addView(r,lp(-1,-2));}}
    private void calc(String k){try{
        if(k.equals("C")){calcValue="0";pendingOp="";calcLeft=0;calcFresh=true;return;}
        if(k.equals("⌫")){calcValue=calcValue.length()>1?calcValue.substring(0,calcValue.length()-1):"0";if(calcValue.equals("-"))calcValue="0";return;}
        if(k.equals("±")||k.equals("%")){double v=Double.parseDouble(calcValue);calcValue=format(k.equals("±")?-v:v/100d);return;}
        if(k.equals("=")||"+−×÷".contains(k)){double v=Double.parseDouble(calcValue);if(!pendingOp.isEmpty()&&!calcFresh){v=pendingOp.equals("+")?calcLeft+v:pendingOp.equals("−")?calcLeft-v:pendingOp.equals("×")?calcLeft*v:calcLeft/v;calcValue=format(v);}calcLeft=v;pendingOp=k.equals("=")?"":k;calcFresh=true;return;}
        if(calcFresh||calcValue.equals("Ошибка")){calcValue="0";calcFresh=false;}if(k.equals(".")){if(!calcValue.contains("."))calcValue+=".";}else if(calcValue.length()<15)calcValue=calcValue.equals("0")?k:calcValue+k;
    }catch(Exception e){calcValue="Ошибка";calcFresh=true;pendingOp="";}}
    private String format(double n){return Double.isFinite(n)?new java.text.DecimalFormat("0.##########",java.text.DecimalFormatSymbols.getInstance(Locale.US)).format(n):"Ошибка";}
    private File privateFiles(){File f=new File(getFilesDir(),"darkew_shell_files");f.mkdirs();return f;}
    private void files(){base("files","Файлы",false);LinearLayout c=card(content);line(c,"Хранилище DARKEW",18,text,true);space(c,8);addButton(c,"Импортировать файл",true,()->pick(PICK_FILE,"*/*"));
        File[] a=privateFiles().listFiles();if(a==null||a.length==0){line(c,"Здесь пока пусто",14,muted,false);return;}
        Arrays.sort(a,Comparator.comparing(File::getName));for(File f:a){if(!f.isFile())continue;TextView v=button(f.getName()+" · "+(f.length()/1024)+" КБ",false,()->new AlertDialog.Builder(this).setTitle(f.getName()).setItems(new String[]{"Экспортировать","Удалить"},(dg,n)->{if(n==0){exportName=f.getName();Intent i=new Intent(Intent.ACTION_CREATE_DOCUMENT);i.addCategory(Intent.CATEGORY_OPENABLE);i.setType("application/octet-stream");i.putExtra(Intent.EXTRA_TITLE,exportName);startActivityForResult(i,EXPORT_FILE);}else new AlertDialog.Builder(this).setMessage("Удалить локальную копию?").setPositiveButton("Удалить",(x,y)->{if(f.delete())event("Файл удалён");files();}).setNegativeButton("Отмена",null).show();}).show());c.addView(v,lp(-1,-2));space(c,6);}}
    private void pick(int request,String type){try{Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT);i.addCategory(Intent.CATEGORY_OPENABLE);i.setType(type);startActivityForResult(i,request);}catch(Exception e){toast("Проводник Android недоступен");}}
    private void gallery(){base("gallery","Галерея",false);LinearLayout c=card(content);line(c,"Фото",19,text,true);line(c,"Открой изображение через системный выбор файлов.",14,muted,false);space(c,10);addButton(c,"Выбрать изображение",true,()->pick(PICK_PHOTO,"image/*"));}
    private void galleryImage(Uri uri){gallery();LinearLayout c=card(content);try{BitmapFactory.Options o=new BitmapFactory.Options();o.inJustDecodeBounds=true;try(InputStream in=getContentResolver().openInputStream(uri)){BitmapFactory.decodeStream(in,null,o);}int sample=1;while(o.outWidth/sample>1600||o.outHeight/sample>1600)sample*=2;o.inJustDecodeBounds=false;o.inSampleSize=sample;Bitmap b;try(InputStream in=getContentResolver().openInputStream(uri)){b=BitmapFactory.decodeStream(in,null,o);}if(b==null)throw new IOException("image");ImageView iv=new ImageView(this);iv.setImageBitmap(b);iv.setAdjustViewBounds(true);iv.setScaleType(ImageView.ScaleType.FIT_CENTER);c.addView(iv,lp(-1,-2));line(c,"Фото открыто локально",13,muted,false);}catch(Exception e){line(c,"Не удалось открыть изображение",14,text,true);}}
    private String safeName(Uri u){String name="file";try(android.database.Cursor c=getContentResolver().query(u,new String[]{OpenableColumns.DISPLAY_NAME},null,null,null)){if(c!=null&&c.moveToFirst()&&c.getString(0)!=null)name=c.getString(0);}catch(Exception ignored){}name=name.replace('/','_').replace('\\','_').replaceAll("[\\p{Cntrl}]","_");if(name.equals(".")||name.equals("..")||name.isEmpty())name="file";return name.length()>140?name.substring(0,140):name;}
    @Override protected void onActivityResult(int req,int result,Intent data){super.onActivityResult(req,result,data);if(result!=RESULT_OK||data==null||data.getData()==null)return;Uri u=data.getData();if(req==PICK_PHOTO){galleryImage(u);return;}if(req==PICK_FILE){File f=new File(privateFiles(),safeName(u));int k=1;String name=f.getName();while(f.exists())f=new File(privateFiles(),k+++"-"+name);final File dest=f;new Thread(()->{try(InputStream in=getContentResolver().openInputStream(u);OutputStream out=new FileOutputStream(dest)){copy(in,out,64L*1024*1024);runOnUiThread(()->{event("Файл импортирован");if(page.equals("files"))files();toast("Сохранено");});}catch(Exception ex){dest.delete();runOnUiThread(()->toast("Не удалось импортировать; лимит 64 МБ"));}}).start();}else if(req==EXPORT_FILE&&!exportName.isEmpty()){final File f=new File(privateFiles(),exportName);new Thread(()->{try(InputStream in=new FileInputStream(f);OutputStream out=getContentResolver().openOutputStream(u)){copy(in,out,64L*1024*1024);runOnUiThread(()->toast("Файл экспортирован"));}catch(Exception ex){runOnUiThread(()->toast("Ошибка экспорта"));}}).start();}}
    private void copy(InputStream in,OutputStream out,long max)throws IOException{if(in==null||out==null)throw new IOException("stream");byte[] buf=new byte[32768];long total=0;int n;while((n=in.read(buf))!=-1){total+=n;if(total>max)throw new IOException("limit");out.write(buf,0,n);}}
    private void web(){base("web","Браузер",false);LinearLayout bar=horizontal();EditText address=field("https://example.com");address.setSingleLine(true);address.setInputType(android.text.InputType.TYPE_CLASS_TEXT|android.text.InputType.TYPE_TEXT_VARIATION_URI);bar.addView(address,new LinearLayout.LayoutParams(0,d(50),1));bar.addView(button("Открыть",true,()->{String u=address.getText().toString().trim();if(!u.contains("://"))u="https://"+u;Uri uri=Uri.parse(u);if(uri.getHost()==null||!"https".equals(uri.getScheme())){toast("Введи HTTPS-адрес");return;}browser.loadUrl(u);}),lp(-2,50));content.addView(bar,lp(-1,-2));space(content,10);
        browser=new WebView(this);browser.setBackgroundColor(0xff20182e);WebSettings ws=browser.getSettings();ws.setAllowFileAccess(false);ws.setAllowContentAccess(false);ws.setJavaScriptEnabled(true);ws.setDomStorageEnabled(true);ws.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);browser.setWebViewClient(new WebViewClient(){@Override public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest req){return !"https".equals(req.getUrl().getScheme());}});browser.setDownloadListener((url,ua,cd,mime,len)->{toast("Загрузка через обычный браузер Android");try{if("https".equals(Uri.parse(url).getScheme()))startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(url)));}catch(Exception ignored){}});content.addView(browser,lp(-1,510));}
    private void clockApp(){base("clock","Часы",false);LinearLayout c=card(content);clock=txt("",58,text,true);c.addView(clock,lp(-1,-2));date=txt("",17,muted,false);c.addView(date,lp(-1,-2));space(c,15);Chronometer timer=new Chronometer(this);timer.setTextColor(text);timer.setTextSize(42);c.addView(timer,lp(-1,-2));final boolean[] running={false};final long[] elapsed={0};addButton(c,"Старт / пауза",true,()->{if(running[0]){elapsed[0]=SystemClock.elapsedRealtime()-timer.getBase();timer.stop();}else{timer.setBase(SystemClock.elapsedRealtime()-elapsed[0]);timer.start();}running[0]=!running[0];});addButton(c,"Сброс",false,()->{timer.stop();running[0]=false;elapsed[0]=0;timer.setBase(SystemClock.elapsedRealtime());});updateClock();}
    private void apps(){base("apps","Программы Android",false);line(content,"Установленные приложения запускаются в обычном Android.",14,muted,false);space(content,10);EditText search=field("Поиск приложений");search.setSingleLine(true);content.addView(search,lp(-1,50));space(content,9);LinearLayout list=vertical();content.addView(list,lp(-1,-2));Intent q=new Intent(Intent.ACTION_MAIN);q.addCategory(Intent.CATEGORY_LAUNCHER);PackageManager pm=getPackageManager();List<ResolveInfo> result=pm.queryIntentActivities(q,0);result.sort(new ResolveInfo.DisplayNameComparator(pm));
        Runnable populate=()->{list.removeAllViews();String filter=search.getText().toString().trim().toLowerCase(Locale.ROOT);for(ResolveInfo app:result){if(app.activityInfo==null||app.activityInfo.packageName.equals(getPackageName()))continue;String name=app.loadLabel(pm).toString();if(!name.toLowerCase(Locale.ROOT).contains(filter))continue;LinearLayout r=horizontal();r.setPadding(d(12),d(8),d(12),d(8));panel(r);ImageView icon=new ImageView(this);icon.setImageDrawable(app.loadIcon(pm));r.addView(icon,lp(38,38));TextView t=txt(name,16,text,true);t.setPadding(d(13),0,0,0);r.addView(t,new LinearLayout.LayoutParams(0,-2,1));r.setClickable(true);r.setFocusable(true);r.setContentDescription(name);r.setOnClickListener(v->{try{Intent i=new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER).setComponent(new ComponentName(app.activityInfo.packageName,app.activityInfo.name));startActivity(i);event("Запущено: "+name);}catch(Exception e){toast("Не удалось запустить");}});list.addView(r,lp(-1,-2));space(list,7);}if(list.getChildCount()==0)line(list,"Ничего не найдено",14,muted,false);};
        search.addTextChangedListener(new TextWatcher(){public void beforeTextChanged(CharSequence s,int a,int c,int d){}public void onTextChanged(CharSequence s,int a,int b,int c){populate.run();}public void afterTextChanged(Editable e){}});populate.run();}
    @Override public void onBackPressed(){if(shade!=null){closeShade();return;}if(browser!=null&&browser.canGoBack()){browser.goBack();return;}if(!page.equals("home")){home();return;}super.onBackPressed();}
    private final class Wallpaper extends View{
        private final Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG);private final Path path=new Path();
        Wallpaper(){super(DarkewHomeActivity.this);setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);}
        @Override protected void onDraw(Canvas c){float w=getWidth(),h=getHeight();int theme=prefs.getInt("wall",0);int[] base=theme==1?new int[]{0xff112731,0xff203f55,0xff172339}:theme==2?new int[]{0xff131726,0xff25344d,0xff121427}:new int[]{0xff171225,0xff42315e,0xff14182d};int hi=theme==1?0xff78efda:theme==2?0xff8cbaff:0xffcda2ff;paint.setShader(new LinearGradient(0,0,w,h,base,null,Shader.TileMode.CLAMP));c.drawRect(0,0,w,h,paint);
            paint.setShader(new RadialGradient(w*.85f,h*.18f,Math.max(w,h)*.57f,new int[]{hi&0x00ffffff|0x65ffffff&0xff000000,hi&0x00ffffff},null,Shader.TileMode.CLAMP));c.drawRect(0,0,w,h,paint);
            for(int i=0;i<3;i++){float y=h*(.24f+i*.23f);path.reset();path.moveTo(-w*.3f,y+h*.23f);path.cubicTo(w*.18f,y-h*.30f,w*.79f,y+h*.4f,w*1.25f,y-h*.10f);path.lineTo(w*1.25f,y+h*.16f);path.cubicTo(w*.62f,y+h*.55f,w*.17f,y-h*.03f,-w*.3f,y+h*.47f);path.close();paint.setShader(new LinearGradient(0,y,w,y+h*.25f,new int[]{0x00ffffff,0x36ffffff,0x06ffffff},null,Shader.TileMode.CLAMP));c.drawPath(path,paint);paint.setShader(null);paint.setColor(0x29ffffff);paint.setStyle(Paint.Style.STROKE);paint.setStrokeWidth(d(1));c.drawPath(path,paint);paint.setStyle(Paint.Style.FILL);}
        }
    }
}
