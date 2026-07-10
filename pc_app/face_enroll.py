"""
人脸录入工具 - AFTA 系统 (分级权限管理)
使用摄像头为授权人员采集人脸参考图像。

功能:
  n/N : 切换人员
  r/R : 切换角色 (管理员/普通用户)
  t/T : 设置通行时段 (终端输入)
  a/A : 添加新授权人员 (终端输入)
  SPACE: 拍照录入
  ESC : 退出
"""

import cv2, os, sys, json, numpy as np, datetime

def put_cn(img, text, pos, size=20, color=(0,255,0)):
    from PIL import Image, ImageDraw, ImageFont
    img_pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(img_pil)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", size)
    except Exception:
        font = ImageFont.load_default()
    draw.text(pos, text, font=font, fill=color[::-1])
    return cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)

BASE = os.path.dirname(os.path.abspath(__file__))
FACES_DIR = os.path.join(BASE, "faces")
FACE_DB_PATH = os.path.join(BASE, "face_db.json")

def load_db():
    if os.path.exists(FACE_DB_PATH):
        with open(FACE_DB_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_db(persons):
    with open(FACE_DB_PATH, "w", encoding="utf-8") as f:
        json.dump(persons, f, ensure_ascii=False, indent=2)

def main():
    persons = load_db()
    if not persons:
        print("[错误] face_db.json 为空")
        return

    print("=" * 60)
    print("  人脸录入工具 - AFTA (分级权限)")
    print("=" * 60)
    for i, p in enumerate(persons):
        rc = "管理员" if p.get("role", "user") == "admin" else "普通用户"
        hp = os.path.exists(os.path.join(FACES_DIR, p["name"] + ".jpg"))
        pm = chr(10003) if hp else chr(10007)
        print("  {}. {} ({}) 照片:{} 时段:{}-{}".format(
            i+1, p["name"], rc, pm,
            p.get("allow_start", "00:00"), p.get("allow_end", "23:59")))
    print()
    print("  n/N切换 r切换角色 t设时段 a添加新人 空格拍照 ESC退出")
    print("=" * 60)

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("[错误] 无法打开摄像头"); return
    sel, cnt, dirty = 0, 0, False

    while True:
        ret, frame = cap.read()
        if not ret: continue
        display = frame.copy()
        h, w = frame.shape[:2]
        bs = min(w, h) * 3 // 5
        cx, cy = w // 2, h // 2
        x1, y1 = max(0, cx-bs//2), max(0, cy-bs//2)
        x2, y2 = min(w, x1+bs), min(h, y1+bs)
        p = persons[sel]
        name = p["name"]
        rc = "管理员" if p.get("role", "user") == "admin" else "普通用户"
        cv2.rectangle(display, (x1, y1), (x2, y2), (0,255,0), 2)
        display = put_cn(display, "将人脸置于框内，按 SPACE 拍照", (10,30), 18, (0,255,0))
        display = put_cn(display, "人员: {}  [n/N]  角色: {} [r切换]".format(name,rc), (10,60), 18, (255,255,0))
        ts = p.get("allow_start","00:00"); te = p.get("allow_end","23:59")
        display = put_cn(display, "时段: {} - {}".format(ts, te), (10,88), 16, (200,200,200))
        pp = os.path.join(FACES_DIR, name+".jpg")
        if os.path.exists(pp):
            display = put_cn(display, "照片: "+chr(10003)+" 已存在", (10,114), 16, (0,255,0))
        else:
            display = put_cn(display, "照片: "+chr(10007)+" 未录入  按空格拍照", (10,114), 16, (0,165,255))
        disp_help = "n/N切换 r角色 t时段 a添加 空格拍照 ESC退出"
        display = put_cn(display, "已摄:{}张 | ".format(cnt)+disp_help, (10,h-20), 12, (120,120,120))
        cv2.imshow("Face Enrollment - AFTA", display)
        key = cv2.waitKey(30) & 0xFF

        if key == 27: break
        elif key in (ord(" "), ord("s"), ord("S")):
            roi = frame[y1:y2, x1:x2]
            # Quality checks
            if roi is None or roi.size == 0 or roi.shape[0] < 60 or roi.shape[1] < 60:
                display = put_cn(display, "! 人脸区域太小或为空，请靠近摄像头", (w//2-160, h//2), 20, (0,0,255))
                cv2.imshow("Face Enrollment - AFTA", display); cv2.waitKey(500)
                continue
            # Blur detection via Laplacian variance
            roi_gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
            laplacian_var = cv2.Laplacian(roi_gray, cv2.CV_64F).var()
            if laplacian_var < 100:
                display = put_cn(display, "! 图像模糊(Laplacian={:.0f})，请重新拍摄".format(laplacian_var),
                                 (w//2-180, h//2), 18, (0,165,255))
                cv2.imshow("Face Enrollment - AFTA", display); cv2.waitKey(500)
                continue
            os.makedirs(FACES_DIR, exist_ok=True)
            ok, buf = cv2.imencode(".jpg", roi)
            if ok:
                with open(pp, "wb") as f_out:
                    f_out.write(buf.tobytes())
            cnt += 1; print("[录入]", name, "->", pp, "Laplacian={:.1f}".format(laplacian_var))
            display = put_cn(display, chr(10003)+" 已保存!", (w//2-80, h//2), 36, (0,255,0))
            cv2.imshow("Face Enrollment - AFTA", display); cv2.waitKey(500)
        elif key in (ord("n"), ord("N")):
            sel = (sel + 1) % len(persons); print("[切换]", persons[sel]["name"])
        elif key in (ord("r"), ord("R")):
            p["role"] = "user" if p.get("role","user")=="admin" else "admin"
            dirty = True
            nc = "管理员" if p["role"]=="admin" else "普通用户"
            print("[角色]", name, "->", nc)
        elif key in (ord("t"), ord("T")):
            print()
            try:
                s = input("  起始(HH:MM 默认00:00): ").strip() or "00:00"
                e = input("  截止(HH:MM 默认23:59): ").strip() or "23:59"
                ok_s = True; ok_e = True
                try:
                    datetime.datetime.strptime(s, "%H:%M")
                except ValueError:
                    ok_s = False
                try:
                    datetime.datetime.strptime(e, "%H:%M")
                except ValueError:
                    ok_e = False
                if ok_s and ok_e:
                    p["allow_start"]=s; p["allow_end"]=e; dirty=True
                    print("  [时段]", name, s+"-"+e)
                else:
                    print("  [错误] 格式 HH:MM (00:00-23:59)")
            except Exception as ex: print("  [错误]", ex)
        elif key in (ord("a"), ord("A")):
            print()
            try:
                nn = input("  姓名: ").strip()
                if not nn: print("  [错误] 姓名不能为空"); continue
                if any(x["name"]==nn for x in persons):
                    print("  [错误] 已存在"); continue
                ri = input("  角色(admin/user 默认user): ").strip().lower()
                nr = "user" if ri!="admin" else "admin"
                ns = input("  起始时间(默认00:00): ").strip() or "00:00"
                ne = input("  截止时间(默认23:59): ").strip() or "23:59"
                # Auto-generate ID
                existing = [int(p.get("person_id","0")) for p in persons if p.get("person_id","").isdigit()]
                nid = "{:03d}".format(max(existing)+1) if existing else "001"
                persons.append({"person_id": nid, "name": nn, "role": nr,
                    "image_path": os.path.join("faces", nn+".jpg"),
                    "allow_start": ns, "allow_end": ne})
                dirty = True; sel = len(persons)-1
                print("  [添加] {} ID:{} 角色:{} 时段:{}-{}".format(nn, nid, nr, ns, ne))
            except Exception as ex: print("  [错误]", ex)

    cap.release(); cv2.destroyAllWindows()
    if dirty: save_db(persons); print("[数据库] 已保存")
    print("\n录入完成! 共保存 {} 张".format(cnt))

if __name__ == "__main__": main()
