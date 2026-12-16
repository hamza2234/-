package com.example.myempty.xray;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.os.Bundle;
import android.view.Gravity;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

public class ProbeActivity extends Activity {
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        try {
            setTheme(android.R.style.Theme_Material_NoActionBar);
            getWindow().setStatusBarColor(Color.rgb(5, 5, 7));
            getWindow().setNavigationBarColor(Color.rgb(5, 5, 7));

            String mode = getIntent() == null ? null : getIntent().getStringExtra("mode");
            if (mode == null || mode.isEmpty()) {
                mode = "all";
            }

            if ("menu".equals(mode)) {
                setContentView(buildMenu());
                return;
            }

            ScrollView scroll = new ScrollView(this);
            scroll.setFillViewport(true);
            scroll.setBackgroundColor(Color.rgb(5, 5, 7));
            scroll.addView(new ProbeView(this, mode));
            setContentView(scroll);
        } catch (Throwable t) {
            TextView error = new TextView(this);
            error.setText("تعذر فتح الشاشة:\n" + android.util.Log.getStackTraceString(t));
            error.setTextSize(12);
            error.setTextColor(Color.rgb(255, 120, 120));
            error.setTextIsSelectable(true);
            error.setPadding(30, 30, 30, 30);
            setContentView(error);
        }
    }

    private FrameLayout buildMenu() {
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(Color.rgb(5, 5, 7));

        LinearLayout panel = new LinearLayout(this);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setPadding(dp(20), dp(28), dp(20), dp(24));
        panel.setBackgroundColor(Color.rgb(17, 17, 22));
        panel.setLayoutParams(new FrameLayout.LayoutParams(
                dp(300), ViewGroup.LayoutParams.MATCH_PARENT, Gravity.END));

        TextView title = new TextView(this);
        title.setText("الخيارات");
        title.setTextSize(24);
        title.setTextColor(Color.rgb(245, 245, 245));
        panel.addView(title);

        TextView sub = new TextView(this);
        sub.setText("اختر القسم المطلوب");
        sub.setTextSize(13);
        sub.setTextColor(Color.rgb(161, 161, 170));
        sub.setPadding(0, dp(4), 0, dp(16));
        panel.addView(sub);

        panel.addView(menuButton("اختبارات", "test"));
        panel.addView(menuButton("خيارات التكوين", "config"));
        panel.addView(closeButton());

        root.addView(panel);
        return root;
    }

    private Button menuButton(String text, final String mode) {
        Button button = new Button(this);
        button.setText(text);
        button.setAllCaps(false);
        button.setTextSize(16);
        button.setTextColor(Color.rgb(245, 245, 245));
        button.setBackgroundColor(Color.rgb(42, 42, 50));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(52));
        lp.topMargin = dp(10);
        button.setLayoutParams(lp);
        button.setOnClickListener(v -> {
            startActivity(new Intent(this, ProbeActivity.class).putExtra("mode", mode));
            finish();
        });
        return button;
    }

    private Button closeButton() {
        Button button = new Button(this);
        button.setText("إغلاق");
        button.setAllCaps(false);
        button.setTextSize(16);
        button.setTextColor(Color.rgb(245, 245, 245));
        button.setBackgroundColor(Color.rgb(32, 32, 38));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(52));
        lp.topMargin = dp(22);
        button.setLayoutParams(lp);
        button.setOnClickListener(v -> finish());
        return button;
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }
}
