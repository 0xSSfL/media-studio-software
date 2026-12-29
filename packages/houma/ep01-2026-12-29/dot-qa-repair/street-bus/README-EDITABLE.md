# Houma EP01 street and bus production repair — editable delta
This ZIP contains corrected source code and the small local bag asset, not the original large media assets. It has NO symlinks. Preserve the historical archive; reconstruct in a new folder.

Required existing historical archive (original source/asset bytes validated against it):
- day-scenes/Houma-EP01-V3-Day-Scenes-Editable.zip
  SHA256 e379241da768c2c11cec96e11a19017ee23037ce73f3230da2f1eab3b442f980
- Context/reference: day-qa/Houma-EP01-V3-Day-QA-Action-Library-Delta.zip SHA256 6085d1d10967e89fda1e67fc81e8ea81c7dfc55a328a9606ce04577169217047
- Context/reference: astra-revision/Houma-EP01-Invitation-Editable-Delta.zip SHA256 ac120e8419290ace5aabd9c5736b734cc8f5109b60ed956dcc660c8d39d5647e
- Context/reference: continuity-opening/Houma-Continuity-Editable.zip SHA256 f6e35ad1fd7fef3abc8d26d1a55192f0fd83856908b33c757dcbed74ed7cb257

Extract the required previous archive into a new folder, then overlay this delta ZIP into that folder. Do not overwrite the historical archive. All 357 inherited source-art, rig and timing dependencies were compared byte-for-byte against the base archive, no mismatches. Verify them with `sha256sum -c asset-dependencies.sha256`. No new media generation or service dependency; existing python/Pillow/Numpy/Scipy/FFmpeg environment.

To reproduce the editable full two-scene visual output:
```
mkdir -p day
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python render.py 2 0 2098
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python render.py 3 0 728
python verify.py
```
The final repair tracks were carefully conformed with accepted exact interior/outside-scope sections stream-copied; a clean full source render is editorially equivalent but its H264 bytes will not necessarily match the conformed deliverables. Final accepted picture-track hashes and scoped patch plan in patch-manifest.json/verification.json. The master audio is not regenerated or included in this delta.
