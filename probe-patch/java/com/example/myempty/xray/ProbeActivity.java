package com.example.myempty.xray;

import android.app.Activity;
import android.graphics.Color;
import android.os.Bundle;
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
}
