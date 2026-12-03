import cv2, numpy as np, sys
D = sys.argv[1]; W, H = 1080, 1920; A = np.load(f"{D}/_work/align.npy", allow_pickle=True).item()
for ang, (k, ox, oy, ysh, y1) in A.items():
    a = cv2.imread(f"{D}/col/do_{ang}.png"); b = cv2.imread(f"{D}/col/po_{ang}.png")
    m = cv2.cvtColor(a, cv2.COLOR_BGR2HSV)[..., 2] > 75; band = m[int(ysh):int(ysh) + 1500]; cols = np.where(band.mean(0) > 0.08)[0]; cx = (cols[0] + cols[-1]) / 2   # silhouette centre on ДО
    S_ = 1920 / 3000; TOPY = 250                                   # ДО rows ysh-… → shoulders at y≈TOPY+70, knees near the bottom
    DX = {'front': 0, '34': 0, 'side': -10}[ang]                    # side: centred on the silhouette so the breast and the back are both whole
    M = np.float32([[S_, 0, W / 2 - cx * S_ + DX], [0, S_, TOPY + 70 - ysh * S_]])
    for nm, im, MM in (("do", a, M), ("po", b, M @ np.float32([[k, 0, ox], [0, k, oy], [0, 0, 1]]))):
        fr = cv2.warpAffine(im, MM, (W, H), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
        fade = np.clip((np.arange(H) - (TOPY - 30)) / 70, 0, 1)[:, None, None]; fr = fr * fade + (1 - fade) * np.float32([40, 12, 0]) * 0.25   # head hidden, fades to deep navy
        cv2.imwrite(f"{D}/_work/p_{nm}_{ang}.png", fr.clip(0, 255).astype(np.uint8))
