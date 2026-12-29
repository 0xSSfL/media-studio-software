# S03 actual workshop arrival [656,728)
Recovered exact previously established workplace stage and chair from owner archive 1ienjnnaUyj49upab1-ZRYOUTwtKvxkM4 (SHA 63268885c748fdc3546c343d1911abf4957ee3624f2a981dbac05438cad3ed6c), original work-source and original Hamza cast from day editable recovery. Existing S02 approved tan shoes, same shoulder backpack (raw asset SHA fce8a6e3d1aceddccb3277a42ab6a79e9430897263229d2f2711d451898693e9), and native 2x drawing wrapper reused. No new design, source voices, or spending.

The giant 08:48 insert no longer hides the arrival. First frame presents actual workshop with Hamza seated on recovered real wooden chair and open directional gaze; Amin approaches from door once, low finite steps around left aisle, stops well away from table. No mirrored bag jump. Final stage exact geometry x588/g552/h320, Hamza x407/g536/h340, chair x407/g540, camera 665,347,1.0, bag on shoulder, tan shoes. Hamza opens eyes and looks toward Amin, expression tracking, not a premature closed grin. For next S04, match tracking at first frame and change to smile when greeting begins; use exact geometry and shoes. This is scoped arrival, not S04 approval.

Render from this directory: OPENBLAS_NUM_THREADS=1 python source/render_arrival.py. Included work plate, chair, carry graphic, exact original timeline/dry and complete layered source dependencies; no other scene assets required. Original work plate is already 1280×720; actor/prop/shadow rasterization at 2x then single downsample, not enlargement of previous video. Actual QA/contact evidence and exact frame receipts included. No audio in picture patch. No publishing or final episode assembly.

## Concatenation-compatible encode
The original arrival MP4 used B-frame reordering, whereas the preceding bus patch had none. For an exact picture-preserving splice, use:

```sh
ffmpeg -i S03-Arrival-00656-00728.mp4 -an -c:v libx264 -preset fast -bf 0 -crf 0 -pix_fmt yuv420p -r 24 -video_track_timescale 12288 -frames:v 72 -movflags +faststart S03-Arrival-00656-00728-NOB.mp4
```

NOB SHA256 `97656551006eb725e3875fb458eaa9d19f1bce75c4b7a9939d6ef96ab34ff2dc`. Compared decoded framemd5 files byte-for-byte: identical. Verified 72 frames, 3.000 s, 24 fps, no B frames, 1280×720 yuv420p, every packet PTS=DTS=512*i and duration 512 at timebase 1/12288. No visual alteration. The original render remains unchanged.

The lossless no-B encode uses High 4:4:4 Predictive profile, incompatible with the bus Constrained Baseline SPS on stream-copy into MP4. Do NOT use NOB for this specific join. The intended concat-compatible candidate matches recovered `s03-bus/render_hd.py` exact encoder settings:

```sh
ffmpeg -threads 1 -i S03-Arrival-00656-00728.mp4 -an -c:v libx264 -profile:v baseline -level:v 3.1 -preset veryfast -crf 16 -threads 1 -g 48 -bf 0 -pix_fmt yuv420p -video_track_timescale 12288 -frames:v 72 S03-Arrival-00656-00728-BASELINE.mp4
```

BASELINE SHA256 `12ecd1b162ea66e7510d543175535dff797778ae98bb629a6b268ed7273b7919`. Versus original decoded image PSNR 48.076dB and SSIM 0.993902. Actual stream-copy concatenation with `Houma-S03-Bus-Picture-0000-0656.mp4` yielded exactly 728 frames at 30.333333s, PTS=DTS=512*i at 1/12288. Decoded per-frame MD5 matched standalone inputs 728/728 (656 bus + 72 arrival). This confirms same decoder state through the join, not just packet count. No audio edits.
