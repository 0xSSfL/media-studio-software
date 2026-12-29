# Houma S03 bus V3 — seated staging and ordinary transit interior

Owner requested both Amin and the silent passenger sit together, passenger looking out bus window; also reject zellige in transit interior. Scene duration and dialogue unchanged. Exact [0,102) exterior retained from S03 V2 picture SHA be104d98ce174356f52895546aea4a4a65f1f5cb0fb931d8dccaef1acc5743da. All [102,656) interior rerendered, including phone POV to remove old material; workshop arrival [656,728) remains separate and untouched.

- Shared existing two-person coach seat, Amin aisle side, unrelated passenger at window. Both hips registered to actual cushion, feet dangle below lip, empty hands rest on lap/seat, no parcel or new interaction, Amin phone retained in same hand and bag rests at side.
- Native side profile adapted from authorized original cartoon head. Burgundy cap, clean-shaven contour reconstructed at native resolution, readable profile eye oriented window-ward.
- bus_trim.py performs editable local repaint of original in-scene art: muted plain teal upholstery, gray-beige transit trim, restored original rails and metal edges; no tile pattern. Keep original window, lighting, perspective, passing Moroccan street.
- Preserve exact existing cue timeline and dry voice audio; separate audio and final arrival remux by root; no new TTS, no paid service, no upload.
- Render source using Python/Pillow/NumPy/SciPy and ffmpeg/libx264. From package root render_hd.py 102 272, 272 442, 442 656; concat_v3.sh retains the exact prior exterior (sibling s03-bus-v2 picture). Complete [0,656) can also be rerendered when packet identity isn't required.
