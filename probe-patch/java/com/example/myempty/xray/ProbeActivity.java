package com.example.myempty.xray;

import android.app.Activity;
import android.graphics.Color;
import android.os.Bundle;
import android.widget.ScrollView;

public class ProbeActivity extends Activity {
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        setTheme(android.R.style.Theme_Material_NoActionBar);
        super.onCreate(savedInstanceState);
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
    }
}
