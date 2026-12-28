# Studio: optional CPU render denoise
Open Image Denoise (OIDN) is available as a standalone local post-processing
step when the installed Blender build lacks OIDN. No external media upload,
no API or new paid service. Do not alter the raw frame or overwrite a master.

Official source: https://www.openimagedenoise.org/downloads.html
Pinned official GitHub release: https://github.com/RenderKit/oidn/releases/tag/v2.5.1
Linux x86_64 TGZ 66,613,458 bytes SHA256
743c3e2aff8c220d5d70fe6cb970fb3d36f2702d2693c61d1d148e404cf37cd6
Apache-2.0 plus included third-party notices; do not commit or redistribute the binary tree.
Install separately after verifying pinned artifact checksum and safe archive paths.

```
python -m unittest discover -s tests -v
python src/oidn_ldr.py raw.png clean.png --binary /path/to/oidnDenoise --threads 2
```

Requires Python, NumPy, Pillow, authorized local CPU binary. Source and output
must be different. Adapter tests validate PFM orientation/color round trip,
truncated input rejection, input-overwrite rejection. Actual local OIDN v2.5.1
CPU RT filter passed on a 640x360 22-spp frame (~1.56s denoise, excluding
small device initialization) and a separate 8-spp phone frame; raw 8-spp SHA
2dd11fef962525fc897285b78cebc871edfd59463a31ec2c86a5e761911dc2aa,
processed output SHA 6880a82c1e586b617931029d5e167effb6b94da15d5cdb8fcf028c6613e79142.
Results visual: substantial speckle reduction and preserved readable time
text, softer detail in smooth areas; LDR color-only filtering, no albedo/normal
auxiliary passes or temporal consistency guarantee. Review actual moving
frames for flicker, text loss, skin/detail smoothing and continuity. No
claim that denoising turns generic geometry into realistic art. Only enable
where the actual rendered result improves. Keep raw frames and manifests.
