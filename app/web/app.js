/* Thai OCR kit - browser UI. Talks only to the local program on 127.0.0.1. */
"use strict";

// ------------------------------------------------------------------ texts
const T = {
  th: {
    tagline: "อ่านข้อความจากเอกสารภาษาไทย · ทำงานในเครื่องนี้เท่านั้น ไม่ส่งข้อมูลออกไปไหน",
    quit: "ปิดโปรแกรม",
    job_banner: "มีงานกำลังทำอยู่ — คลิกเพื่อดูความคืบหน้า",
    home_q: "ต้องการทำอะไร?",
    one_title: "ลองกับไฟล์เดียว",
    one_desc: "ลากไฟล์มาวาง ดูผลทันที เหมาะสำหรับลองก่อนทำจริง",
    batch_title: "แปลงเอกสารจำนวนมาก",
    batch_desc: "เลือกโฟลเดอร์ แล้วให้โปรแกรมอ่านทุกไฟล์ (หลายพันหน้าได้) ได้ผลเป็น Excel และไฟล์ข้อความ",
    home_foot: "รองรับ PDF, JPG/JPEG, PNG, TIFF · อ่านเอกสารพิมพ์ได้ดี แต่ไม่รองรับลายมือ",
    back_home: "‹ กลับหน้าแรก",
    drop_main: "ลากไฟล์มาวางที่นี่ หรือคลิกเพื่อเลือกไฟล์",
    drop_sub: "PDF, JPG/JPEG, PNG, TIFF",
    photo_check: "เป็นภาพถ่ายจากมือถือ (ปรับหน้ากระดาษให้เรียบก่อนอ่าน)",
    show_boxes: "แสดงกรอบบรรทัด",
    legend_ok: "อ่านได้มั่นใจ",
    legend_warn: "ควรตรวจทาน",
    dl_title: "โมเดลลายมือยังไม่ได้ติดตั้งในเครื่องนี้",
    dl_desc: "ดาวน์โหลดครั้งเดียว ประมาณ 1 GB (ใช้เวลาประมาณ 2–15 นาที ขึ้นกับอินเทอร์เน็ต) หลังจากนั้นใช้งานได้โดยไม่ต้องต่ออินเทอร์เน็ต",
    dl_resume_desc: "ดาวน์โหลดค้างไว้ {p}% — กดเพื่อดาวน์โหลดต่อจากเดิม",
    dl_btn: "⬇ ดาวน์โหลดโมเดลลายมือ",
    dl_resume_btn: "⬇ ดาวน์โหลดต่อ",
    dl_cancel: "ยกเลิก",
    dl_running: "กำลังดาวน์โหลดโมเดลลายมือ…",
    dl_verifying: "กำลังตรวจสอบความถูกต้องของไฟล์…",
    dl_meta: "{a} / {b} · {s}/วินาที · เหลือประมาณ {t}",
    dl_done: "ติดตั้งโมเดลลายมือเรียบร้อยแล้ว ✓",
    dl_cancelled: "ยกเลิกแล้ว — ส่วนที่ดาวน์โหลดไว้ยังอยู่ กดดาวน์โหลดต่อได้",
    dl_err_title: "ดาวน์โหลดไม่สำเร็จ",
    dl_err_network: "เชื่อมต่อไม่ได้ — เครือข่ายบริษัทอาจบล็อกเว็บไซต์ Hugging Face",
    dl_err_http: "เซิร์ฟเวอร์ปฏิเสธการดาวน์โหลด",
    dl_err_not_found: "ไม่พบไฟล์ในโฟลเดอร์ที่ตั้งไว้ (model_source.txt)",
    dl_err_disk_full: "พื้นที่ดิสก์ไม่พอ ต้องมีที่ว่างอย่างน้อยประมาณ 1.2 GB",
    dl_err_bad_hash: "ไฟล์ที่ได้ไม่ถูกต้อง (อาจเสียระหว่างดาวน์โหลด) ลองใหม่อีกครั้ง",
    dl_err_unknown: "เกิดข้อผิดพลาด",
    dl_retry: "ลองใหม่",
    dl_manual: "ดาวน์โหลดเองหรือให้ฝ่าย IT ช่วย",
    dl_manual_body: "ดาวน์โหลด 2 ไฟล์นี้จาก <a href=\"{u}\" target=\"_blank\" rel=\"noopener\">หน้าโมเดลบน Hugging Face</a>: <code>{f1}</code> และ <code>{f2}</code> แล้วคัดลอกไปไว้ที่ <code>{d}</code> แล้วกด \"ลองใหม่\" · หรือให้ IT ใส่ที่อยู่โฟลเดอร์กลาง/เว็บภายในบริษัทที่มีไฟล์นี้ ไว้ในไฟล์ <code>addons\\handwriting\\model_source.txt</code>",
    dl_open_folder: "เปิดโฟลเดอร์",
    dl_needed: "ต้องดาวน์โหลดโมเดลลายมือก่อน",
    m_h: "ใช้โมเดลไหน?",
    m_print: "ตัวพิมพ์ (เร็ว)",
    m_print_d: "เอกสารพิมพ์ สแกน PDF · ประมาณ 100–250 หน้า/นาที",
    m_auto: "อัตโนมัติ (แนะนำถ้ามีลายมือปน)",
    m_auto_d: "อ่านด้วยโมเดลตัวพิมพ์ก่อน หน้าหรือช่องที่ความมั่นใจต่ำกว่าเกณฑ์ จะอ่านซ้ำด้วยโมเดลลายมือ · เร็วเกือบเท่าตัวพิมพ์ถ้าลายมือมีไม่มาก",
    m_hand: "ลายมือ / ภาพถ่าย (ช้ามาก)",
    m_hand_d: "ใช้โมเดลลายมือ (Typhoon OCR) ทุกหน้า · ประมาณ 15–40 วินาทีต่อหน้า (ขึ้นกับเครื่อง) เหมาะกับงานไม่กี่ร้อยหน้า",
    m_missing: "ชุดโปรแกรมนี้ไม่มีส่วนเสริมโมเดลลายมือ (โฟลเดอร์ addons\\handwriting) — ใช้ไฟล์ zip ชุดล่าสุด",
    one_model: "โมเดล:",
    one_m_print: "ตัวพิมพ์ (เร็ว)",
    one_m_hand: "ลายมือ (ช้า)",
    reading_hand: "กำลังอ่านด้วยโมเดลลายมือ… ใช้เวลาประมาณ 15–40 วินาทีต่อหน้า",
    read_done_hand: "อ่านด้วยโมเดลลายมือเสร็จใน {s} วินาที",
    st_loading: "กำลังโหลดโมเดลลายมือ… (ครั้งแรกอาจใช้เวลาสักครู่)",
    e_handwriting_missing: "ยังไม่ได้ติดตั้งโมเดลลายมือ — กดดาวน์โหลดโมเดลลายมือก่อน",
    e_handwriting_failed: "เปิดโมเดลลายมือไม่สำเร็จ (อาจถูกโปรแกรมป้องกันไวรัสหรือนโยบายบริษัทบล็อก) — ติดต่อผู้ดูแลระบบ",
    add_label: "เพิ่มช่องแบบค้นหาจากคำ",
    label_kind: "🔎 ค้นหาจากคำ — ใช้ได้แม้ตำแหน่งในแต่ละใบไม่ตรงกัน",
    box_kind: "▭ ตำแหน่งบนหน้า",
    label_keys_ph: "คำที่อยู่หน้าค่า เช่น เลขที่เอกสาร, No.",
    label_first: "เอาแค่คำแรก",
    e_no_keys: "ช่องแบบค้นหาจากคำต้องมีคำค้นอย่างน้อย 1 คำ",
    not_found: "(ไม่พบคำนี้ในหน้า)",
    fl_h: "ติดธงหน้าที่ควรตรวจ",
    fl_th: "เกณฑ์ความมั่นใจ",
    fl_explain_full: "หน้าที่อ่านได้ความมั่นใจต่ำกว่า <b>{p}</b> จะถูกติดธง ⚠ ให้คนตรวจ · ยิ่งตั้งสูง ยิ่งติดธงมาก (ตรวจละเอียดขึ้น)",
    fl_explain_areas: "ช่องที่อ่านได้ความมั่นใจต่ำกว่า <b>{p}</b> (หรือว่าง) จะถูกติดธง ⚠ และไฮไลต์เฉพาะช่องนั้นใน Excel",
    fl_page: "ค่าเฉลี่ยทั้งหน้า (แนะนำ)",
    fl_page_d: "ติดธงเมื่อความมั่นใจเฉลี่ยของหน้าต่ำกว่าเกณฑ์",
    fl_line: "ทุกบรรทัด (เข้มงวด)",
    fl_line_d: "ติดธงถ้ามีบรรทัดใดบรรทัดหนึ่งต่ำกว่าเกณฑ์ เหมาะกับเอกสารที่ตัวเลขทุกตัวสำคัญ — ธงจะเยอะขึ้น",
    fl_excel: "ไฮไลต์สีเหลืองใน Excel และรวมไว้ในแผ่นงาน \"ควรตรวจ\" พร้อมเหตุผล (เปิดเสมอ)",
    fl_rename: "เติมคำต่อท้ายชื่อไฟล์ .txt ของเอกสารที่ต้องตรวจ:",
    fl_example: "ตัวอย่าง: {a} → <b>{b}</b>",
    fl_mark: "ใส่ ⚠ ที่หัวหน้าที่ต้องตรวจ ในไฟล์ .txt (บอกว่าหน้าไหน และความมั่นใจเท่าไร)",
    fl_copy: "คัดลอกไฟล์ต้นฉบับที่ต้องตรวจ ไปไว้ในโฟลเดอร์ \"ควรตรวจ (to check)\" ให้คนตรวจเปิดง่าย",
    fl_empty: "ติดธงหน้าหรือช่องที่ไม่พบข้อความเลยด้วย",
    fl_tip: "💡 เปลี่ยนเกณฑ์ภายหลังได้: ตั้งค่าใหม่แล้วเริ่มงานเดิมอีกครั้ง ระบบจะสร้างผลลัพธ์ใหม่ทันทีโดยไม่ต้องอ่านซ้ำ",
    review_line2: "⚠ {n} หน้า จาก {d} ไฟล์ ต่ำกว่าเกณฑ์ {p} — ไฮไลต์สีเหลืองใน Excel (แผ่นงาน \"ควรตรวจ\")",
    review_none2: "ทุกหน้าผ่านเกณฑ์ {p}",
    open_check: "เปิดโฟลเดอร์ควรตรวจ",
    legend_th: "(ต่ำกว่า {p})",
    copy: "คัดลอกข้อความ",
    download_all: "ดาวน์โหลด .txt (ทุกหน้า)",
    one_hint: "แก้ไขข้อความในกล่องได้ก่อนคัดลอก · ถ้ามีหลายไฟล์ ให้ใช้ \"แปลงเอกสารจำนวนมาก\" จะเร็วกว่ามาก",
    page_of: "หน้า {a} / {b}",
    reading: "กำลังอ่าน…",
    read_done: "อ่านเสร็จใน {s} วินาที · {n} บรรทัด",
    read_photo_note: " · (โหมดภาพถ่าย: ไม่แสดงกรอบ)",
    reading_page: "กำลังอ่านหน้า {a} / {b}…",
    copied: "คัดลอกแล้ว",
    uploading: "กำลังเปิดไฟล์…",
    s1: "เลือกเอกสาร", s2: "วิธีอ่าน", s3: "ผลลัพธ์และเริ่ม",
    s1_h: "เอกสารอยู่ในโฟลเดอร์ไหน?",
    pick_folder: "เลือกโฟลเดอร์…",
    or: "หรือ",
    folder_ph: "วางที่อยู่โฟลเดอร์ เช่น D:\\เอกสาร\\2569",
    check: "ตรวจ",
    subfolders: "รวมไฟล์ในโฟลเดอร์ย่อยด้วย",
    scanning: "กำลังสำรวจไฟล์… (ถ้ามีไฟล์เยอะอาจใช้เวลาสักครู่)",
    found: "พบ {d} ไฟล์ รวม {p} หน้า",
    found_none: "ไม่พบไฟล์ที่รองรับในโฟลเดอร์นี้ (PDF, JPG/JPEG, PNG, TIFF)",
    bad_files: "{n} ไฟล์เปิดไม่ได้ จะถูกข้ามไป (ดูรายชื่อ)",
    previous: "โฟลเดอร์นี้เคยทำไปแล้วบางส่วน — ถ้าตั้งค่าเหมือนเดิม โปรแกรมจะทำต่อจากที่ค้างไว้ ไม่ต้องเริ่มใหม่",
    next: "ถัดไป ›", back: "‹ ย้อนกลับ",
    s2_h1: "อ่านส่วนไหนของหน้า?",
    mode_full: "ทั้งหน้า",
    mode_full_d: "ได้ข้อความทั้งหมดของทุกหน้า",
    mode_areas: "เฉพาะบางช่อง",
    mode_areas_d: "เลือกตำแหน่ง เช่น เลขที่เอกสาร วันที่ ยอดเงิน — ได้ตาราง Excel หนึ่งแถวต่อหน้า (เหมาะกับแบบฟอร์มที่หน้าตาเหมือนกัน)",
    areas_help: "<b>ลากเมาส์บนภาพ</b>เพื่อตีกรอบช่องที่ต้องการ (ลากซ้ำเพื่อเพิ่มหลายช่อง) แล้วตั้งชื่อแต่ละช่อง (ชื่อจะเป็นหัวคอลัมน์ใน Excel) · ถ้าตำแหน่งในแต่ละใบไม่ตรงกัน ใช้ <b>🔎 ค้นหาจากคำ</b> แทน · ลากกรอบเพื่อย้าย ลากมุมขวาล่างเพื่อปรับขนาด · <b>ตีกรอบให้ใหญ่กว่าข้อความเล็กน้อย</b> เผื่อเอกสารแต่ละใบเลื่อนไม่เท่ากัน",
    sample_file: "ไฟล์ตัวอย่าง:",
    tpl_use: "— ใช้แม่แบบที่บันทึกไว้ —",
    areas_empty: "ยังไม่มีช่อง — ลากเมาส์บนภาพทางซ้ายเพื่อเพิ่ม",
    test_areas: "ทดสอบอ่านช่องเหล่านี้",
    tpl_save: "บันทึกเป็นแม่แบบ",
    clear: "ล้างทั้งหมด",
    area_default: "ช่องที่ {n}",
    area_name_ph: "ชื่อช่อง เช่น เลขที่เอกสาร",
    not_tested: "กด \"ทดสอบอ่าน\" เพื่อดูผล",
    empty_result: "(ไม่พบข้อความ)",
    tpl_name_q: "ตั้งชื่อแม่แบบ (เช่น ใบแจ้งหนี้ บริษัท ก):",
    tpl_saved: "บันทึกแม่แบบแล้ว — ส่งต่อให้เพื่อนร่วมงานได้ที่โฟลเดอร์ templates",
    clear_q: "ลบกรอบทั้งหมด?",
    s2_h2: "อ่านหน้าไหน?",
    pg_all: "ทุกหน้า", pg_first: "เฉพาะหน้าแรก", pg_last: "เฉพาะหน้าสุดท้าย", pg_custom: "กำหนดเอง (หน้าของแต่ละไฟล์)",
    pg_will: "→ จะอ่าน {p} หน้า จาก {d} ไฟล์ (เลขหน้านับแยกในแต่ละไฟล์)",
    pg_custom_ph: "เช่น 1-3, 5",
    s2_h3: "เอกสารเป็นแบบไหน?",
    kind_scan: "ไฟล์สแกน หรือ PDF (แนะนำ)",
    kind_scan_d: "เอกสารที่สแกนมา หรือ PDF จากคอมพิวเตอร์",
    kind_photo: "ภาพถ่ายจากมือถือ",
    kind_photo_d: "ปรับหน้ากระดาษที่โค้งงอให้เรียบก่อนอ่าน (ช้ากว่าประมาณ 2 เท่า)",
    s3_h1: "ต้องการผลแบบไหน?",
    o_xlsx: "<b>ไฟล์ Excel สรุปผล</b> (แนะนำ) — ข้อความทุกหน้า + รายการหน้าที่ควรตรวจทาน",
    o_txt: "<b>ไฟล์ข้อความ .txt</b> หนึ่งไฟล์ต่อเอกสาร (เก็บโครงสร้างโฟลเดอร์เดิม)",
    o_csv: "ไฟล์ CSV (สำหรับนำเข้าระบบอื่น)",
    o_json: "ไฟล์ JSON พร้อมตำแหน่งบรรทัด (สำหรับโปรแกรมเมอร์)",
    s3_h2: "บันทึกผลไว้ที่",
    change: "เปลี่ยน…",
    s3_h3: "ความเร็ว",
    sp_fast: "เร็วที่สุด",
    sp_fast_d: "ใช้ทุกแกนของ CPU · ยังใช้งานอื่นได้ แต่อาจหน่วงบ้าง",
    sp_half: "ครึ่งเครื่อง",
    sp_half_d: "ช้ากว่าประมาณ 2 เท่า แต่เครื่องยังลื่น",
    summary: "จะอ่าน <b>{p}</b> หน้า จาก <b>{d}</b> ไฟล์ · ใช้เวลาประมาณ <b>{t}</b>",
    tip1: "ถ้าเป็นโน้ตบุ๊ก ให้เสียบสายชาร์จไว้ ระหว่างทำงานคอมจะไม่เข้าโหมดพักเอง",
    tip2: "กดหยุดกลางคันได้ ผลที่อ่านแล้วไม่หาย กดเริ่มอีกครั้งจะทำต่อจากที่ค้าง",
    tip3: "ปิดหน้าเว็บได้ งานยังทำต่อ แต่ห้ามปิดหน้าต่างสีดำ",
    start: "เริ่มอ่านเอกสาร",
    pages_lbl: "หน้า", eta_lbl: "เวลาที่เหลือ", rate_lbl: "หน้า/นาที",
    st_starting: "กำลังเริ่ม…", st_scanning: "กำลังสำรวจไฟล์…", st_running: "กำลังอ่านเอกสาร…",
    st_pausing: "กำลังพัก… (รออ่านหน้าที่ค้างให้เสร็จ)", st_paused: "พักไว้", st_stopping: "กำลังหยุด…",
    st_writing: "กำลังสร้างไฟล์ผลลัพธ์…", st_done: "✅ เสร็จแล้ว!", st_stopped: "หยุดแล้ว", st_failed: "เกิดข้อผิดพลาด",
    current: "กำลังอ่าน: {f}",
    using_cores: "ใช้ {n} แกนประมวลผล",
    done_line: "อ่าน {p} หน้า ใช้เวลา {t}",
    review_line: "⚠ มี {n} หน้าที่ควรตรวจทาน (ไฮไลต์สีเหลืองใน Excel และอยู่ในแผ่นงาน \"ควรตรวจ\")",
    review_none: "ทุกหน้าอ่านได้ด้วยความมั่นใจสูง",
    stopped_line: "ผลที่อ่านแล้วถูกบันทึกไว้ · เริ่มงานเดิมอีกครั้งจะทำต่อจากหน้าที่ค้าง",
    resumed: "ทำต่อจากครั้งก่อน: ข้าม {n} หน้าที่อ่านไว้แล้ว",
    errors: "{n} หน้ามีปัญหา (ดูรายละเอียด)",
    bad_skipped: "{n} ไฟล์เปิดไม่ได้และถูกข้าม (รายชื่ออยู่ใน Excel)",
    pause: "⏸ พักไว้ก่อน", resume: "▶ ทำต่อ", stop: "■ หยุด",
    stop_q: "หยุดงานนี้?\n\nผลที่อ่านแล้วจะถูกบันทึกไว้ ถ้าเริ่มงานเดิมอีกครั้งจะทำต่อจากที่ค้าง",
    open_xlsx: "เปิดไฟล์ Excel", open_folder: "เปิดโฟลเดอร์ผลลัพธ์", new_job: "เริ่มงานใหม่",
    keep_open: "ปิดหน้าเว็บนี้ได้ งานยังทำต่อ — แต่ห้ามปิดหน้าต่างสีดำ (เปิดหน้านี้ใหม่ได้จาก Start OCR)",
    quit_q: "ปิดโปรแกรม?",
    quit_job_q: "มีงานกำลังทำอยู่ ปิดโปรแกรมตอนนี้งานจะหยุด (ผลที่อ่านแล้วไม่หาย และทำต่อได้ภายหลัง)\n\nปิดเลยไหม?",
    closed: "ปิดโปรแกรมแล้ว ปิดแท็บนี้ได้เลย",
    min: "{n} นาที", hr_min: "{h} ชม. {m} นาที", lt_min: "ไม่ถึง 1 นาที", sec: "{n} วินาที",
    e_folder_not_found: "ไม่พบโฟลเดอร์นี้ ลองเลือกใหม่อีกครั้ง",
    e_bad_pages: "รูปแบบเลขหน้าไม่ถูกต้อง ตัวอย่างที่ถูก: 1-3, 5",
    e_no_areas: "กรุณาตีกรอบอย่างน้อย 1 ช่อง",
    e_outdir_not_writable: "บันทึกในโฟลเดอร์นี้ไม่ได้ ลองเลือกที่อื่น",
    e_job_running: "มีงานกำลังทำอยู่ รอให้เสร็จหรือหยุดก่อน",
    e_cannot_open: "เปิดไฟล์นี้ไม่ได้ (ไฟล์เสียหรือมีรหัสผ่าน)",
    e_unsupported: "ไม่รองรับไฟล์ชนิดนี้ ใช้ PDF, JPG/JPEG, PNG หรือ TIFF",
    e_generic: "เกิดข้อผิดพลาด: {m}",
    e_offline: "ติดต่อโปรแกรมไม่ได้ — หน้าต่างสีดำถูกปิดหรือเปล่า? เปิด Start OCR ใหม่อีกครั้ง",
  },
  en: {
    tagline: "Read text from Thai documents · runs on this computer only, nothing is uploaded",
    quit: "Quit",
    job_banner: "A job is running — click to see progress",
    home_q: "What would you like to do?",
    one_title: "Try one file",
    one_desc: "Drop in a file and see the result right away. Good for a quick check before a big run.",
    batch_title: "Convert many documents",
    batch_desc: "Pick a folder and let it read every file (thousands of pages). Results go to Excel and text files.",
    home_foot: "PDF, JPG/JPEG, PNG, TIFF · Works well on printed documents, not handwriting",
    back_home: "‹ Back to start",
    drop_main: "Drop a file here, or click to choose one",
    drop_sub: "PDF, JPG/JPEG, PNG, TIFF",
    photo_check: "This is a phone photo (flatten the page before reading)",
    show_boxes: "Show line boxes",
    legend_ok: "Read confidently",
    legend_warn: "Please check",
    dl_title: "The handwriting model isn't installed on this computer yet",
    dl_desc: "One-time download of about 1 GB (roughly 2–15 minutes depending on your internet). After that it works offline.",
    dl_resume_desc: "Download stopped at {p}% — click to continue where it left off",
    dl_btn: "⬇ Download the handwriting model",
    dl_resume_btn: "⬇ Continue download",
    dl_cancel: "Cancel",
    dl_running: "Downloading the handwriting model…",
    dl_verifying: "Checking the downloaded files…",
    dl_meta: "{a} / {b} · {s}/s · about {t} left",
    dl_done: "Handwriting model installed ✓",
    dl_cancelled: "Cancelled — what was downloaded is kept, you can continue later",
    dl_err_title: "Download failed",
    dl_err_network: "Cannot connect — the company network may block Hugging Face",
    dl_err_http: "The server refused the download",
    dl_err_not_found: "The files were not found in the folder set in model_source.txt",
    dl_err_disk_full: "Not enough disk space — about 1.2 GB free is needed",
    dl_err_bad_hash: "The downloaded file is damaged — please try again",
    dl_err_unknown: "Something went wrong",
    dl_retry: "Try again",
    dl_manual: "Download it yourself or ask IT",
    dl_manual_body: "Download these 2 files from <a href=\"{u}\" target=\"_blank\" rel=\"noopener\">the model page on Hugging Face</a>: <code>{f1}</code> and <code>{f2}</code>, copy them into <code>{d}</code>, then click \"Try again\" · Or IT can put a shared folder or internal web address holding these files into <code>addons\\handwriting\\model_source.txt</code>",
    dl_open_folder: "Open folder",
    dl_needed: "Download the handwriting model first",
    m_h: "Which model?",
    m_print: "Printed (fast)",
    m_print_d: "Printed, scanned and PDF documents · about 100–250 pages/min",
    m_auto: "Automatic (recommended if some pages are handwritten)",
    m_auto_d: "Reads with the printed model first; pages or fields below the threshold are read again with the handwriting model · nearly as fast as printed when handwriting is rare",
    m_hand: "Handwriting / photos (very slow)",
    m_hand_d: "Handwriting model (Typhoon OCR) on every page · about 15–40 s per page (depends on the PC), for a few hundred pages",
    m_missing: "This copy has no handwriting add-on (addons\\handwriting folder) — use the latest zip",
    one_model: "Model:",
    one_m_print: "Printed (fast)",
    one_m_hand: "Handwriting (slow)",
    reading_hand: "Reading with the handwriting model… about 15–40 s per page",
    read_done_hand: "Read with the handwriting model in {s} s",
    st_loading: "Loading the handwriting model… (may take a moment the first time)",
    e_handwriting_missing: "The handwriting model isn't installed — download it first",
    e_handwriting_failed: "Could not start the handwriting model (antivirus or company policy may block it) — contact IT",
    add_label: "Add a field found by keyword",
    label_kind: "🔎 Found by keyword — works even if its position moves",
    box_kind: "▭ Position on the page",
    label_keys_ph: "Label before the value, e.g. Invoice No., เลขที่",
    label_first: "First word only",
    e_no_keys: "A keyword field needs at least one keyword",
    not_found: "(keyword not found on this page)",
    fl_h: "Flag pages to check",
    fl_th: "Confidence threshold",
    fl_explain_full: "Pages read with confidence below <b>{p}</b> are flagged ⚠ for a person to check · higher = more flags (stricter)",
    fl_explain_areas: "Fields read below <b>{p}</b> (or empty) are flagged ⚠ and that exact cell is highlighted in Excel",
    fl_page: "Page average (recommended)",
    fl_page_d: "Flag when the page's average confidence is below the threshold",
    fl_line: "Every line (strict)",
    fl_line_d: "Flag if any single line is below the threshold. For documents where every number matters — more flags",
    fl_excel: "Highlight yellow in Excel and list on the \"To check\" sheet with the reason (always on)",
    fl_rename: "Add this to the .txt name of documents that need checking:",
    fl_example: "Example: {a} → <b>{b}</b>",
    fl_mark: "Put ⚠ on flagged page headers inside the .txt (which page, what confidence)",
    fl_copy: "Copy the original files that need checking into a \"ควรตรวจ (to check)\" folder for reviewers",
    fl_empty: "Also flag pages or fields where no text was found",
    fl_tip: "💡 You can change the threshold later: change it and start the same job again — results are rewritten in seconds without re-reading",
    review_line2: "⚠ {n} pages in {d} files are below the {p} threshold — highlighted yellow in Excel (\"To check\" sheet)",
    review_none2: "Every page passed the {p} threshold",
    open_check: "Open the to-check folder",
    legend_th: "(below {p})",
    copy: "Copy text",
    download_all: "Download .txt (all pages)",
    one_hint: "You can edit the text before copying · For many files use \"Convert many documents\", it is much faster",
    page_of: "Page {a} / {b}",
    reading: "Reading…",
    read_done: "Read in {s} s · {n} lines",
    read_photo_note: " · (photo mode: boxes hidden)",
    reading_page: "Reading page {a} / {b}…",
    copied: "Copied",
    uploading: "Opening file…",
    s1: "Choose documents", s2: "How to read", s3: "Output & start",
    s1_h: "Which folder are the documents in?",
    pick_folder: "Choose folder…",
    or: "or",
    folder_ph: "Paste a folder path, e.g. D:\\Documents\\2026",
    check: "Check",
    subfolders: "Include files in subfolders",
    scanning: "Looking through the files… (may take a moment for big folders)",
    found: "Found {d} files, {p} pages in total",
    found_none: "No supported files in this folder (PDF, JPG/JPEG, PNG, TIFF)",
    bad_files: "{n} files cannot be opened and will be skipped (show list)",
    previous: "This folder was partly done before — with the same settings it continues where it stopped",
    next: "Next ›", back: "‹ Back",
    s2_h1: "Which part of the page?",
    mode_full: "Full page",
    mode_full_d: "All the text on every page",
    mode_areas: "Selected areas only",
    mode_areas_d: "Pick spots such as document no., date, amount — one Excel row per page (best for forms with the same layout)",
    areas_help: "<b>Drag on the picture</b> to draw a box around each field (drag again for more fields), then name it (the name becomes the Excel column) · If the position varies between documents, use <b>🔎 found by keyword</b> instead · Drag a box to move it, drag its bottom-right corner to resize · <b>Make boxes a little bigger than the text</b>, as documents shift slightly",
    sample_file: "Sample file:",
    tpl_use: "— Use a saved template —",
    areas_empty: "No areas yet — drag on the picture to add one",
    test_areas: "Test these areas",
    tpl_save: "Save as template",
    clear: "Clear all",
    area_default: "Field {n}",
    area_name_ph: "Field name, e.g. Invoice no.",
    not_tested: "Press \"Test\" to see what is read",
    empty_result: "(no text found)",
    tpl_name_q: "Template name (e.g. Invoice - Company A):",
    tpl_saved: "Template saved — share it with colleagues from the templates folder",
    clear_q: "Remove all boxes?",
    s2_h2: "Which pages?",
    pg_all: "All pages", pg_first: "First page only", pg_last: "Last page only", pg_custom: "Custom (pages of each file)",
    pg_will: "→ will read {p} pages from {d} files (page numbers count within each file)",
    pg_custom_ph: "e.g. 1-3, 5",
    s2_h3: "What kind of documents?",
    kind_scan: "Scans or PDFs (recommended)",
    kind_scan_d: "Scanned documents or PDFs from a computer",
    kind_photo: "Phone photos",
    kind_photo_d: "Flattens curled pages before reading (about 2x slower)",
    s3_h1: "What results do you want?",
    o_xlsx: "<b>Excel summary</b> (recommended) — text of every page + list of pages to check",
    o_txt: "<b>Text files (.txt)</b>, one per document (keeps the folder structure)",
    o_csv: "CSV file (for importing into other systems)",
    o_json: "JSON with line positions (for programmers)",
    s3_h2: "Save results to",
    change: "Change…",
    s3_h3: "Speed",
    sp_fast: "Fastest",
    sp_fast_d: "Uses every CPU core · you can keep working, it may feel a bit slower",
    sp_half: "Half the computer",
    sp_half_d: "About 2x slower, the computer stays smooth",
    summary: "Will read <b>{p}</b> pages from <b>{d}</b> files · about <b>{t}</b>",
    tip1: "On a laptop, keep the charger plugged in. The computer won't go to sleep during the job.",
    tip2: "You can stop at any time without losing results. Starting the same job again continues where it stopped.",
    tip3: "You can close this web page and the job keeps going, but don't close the black window.",
    start: "Start reading",
    pages_lbl: "pages", eta_lbl: "time left", rate_lbl: "pages/min",
    st_starting: "Starting…", st_scanning: "Looking through files…", st_running: "Reading documents…",
    st_pausing: "Pausing… (finishing pages in progress)", st_paused: "Paused", st_stopping: "Stopping…",
    st_writing: "Writing result files…", st_done: "✅ Done!", st_stopped: "Stopped", st_failed: "Something went wrong",
    current: "Reading: {f}",
    using_cores: "using {n} CPU cores",
    done_line: "Read {p} pages in {t}",
    review_line: "⚠ {n} pages should be checked (highlighted yellow in Excel, listed on the \"To check\" sheet)",
    review_none: "Every page was read with high confidence",
    stopped_line: "Results so far are saved · Start the same job again to continue",
    resumed: "Continuing from last time: skipped {n} pages already read",
    errors: "{n} pages had problems (details)",
    bad_skipped: "{n} files could not be opened and were skipped (listed in Excel)",
    pause: "⏸ Pause", resume: "▶ Resume", stop: "■ Stop",
    stop_q: "Stop this job?\n\nResults so far are kept. Starting the same job again continues where it stopped.",
    open_xlsx: "Open Excel file", open_folder: "Open results folder", new_job: "Start a new job",
    keep_open: "You can close this page and the job keeps going — but don't close the black window (reopen with Start OCR)",
    quit_q: "Quit the program?",
    quit_job_q: "A job is running. Quitting stops it (results so far are kept and it can continue later).\n\nQuit anyway?",
    closed: "The program has closed. You can close this tab.",
    min: "{n} min", hr_min: "{h} h {m} min", lt_min: "under 1 min", sec: "{n} s",
    e_folder_not_found: "Folder not found. Please choose it again.",
    e_bad_pages: "Page list not understood. Example: 1-3, 5",
    e_no_areas: "Please draw at least one box",
    e_outdir_not_writable: "Cannot save to that folder. Please choose another one.",
    e_job_running: "A job is already running. Wait for it or stop it first.",
    e_cannot_open: "Cannot open this file (damaged or password-protected)",
    e_unsupported: "This file type is not supported. Use PDF, JPG/JPEG, PNG or TIFF.",
    e_generic: "Something went wrong: {m}",
    e_offline: "Cannot reach the program — was the black window closed? Open Start OCR again.",
  },
};
let LANG = (() => { try { return localStorage.getItem("lang") || "th"; } catch { return "th"; } })();
function t(k, v = {}) {
  let s = T[LANG][k] ?? T.en[k] ?? k;
  for (const [a, b] of Object.entries(v)) s = s.split("{" + a + "}").join(b);
  return s;
}
function applyLang() {
  document.documentElement.lang = LANG;
  document.querySelectorAll("[data-t]").forEach(el => { el.innerHTML = t(el.dataset.t); });
  document.querySelectorAll("[data-tp]").forEach(el => { el.placeholder = t(el.dataset.tp); });
  $("#langBtn").textContent = LANG === "th" ? "EN" : "ไทย";
  if (B.scan) renderScan();
  renderAreas();
  if (!$("#step3").classList.contains("hidden")) { estimate(); flagUI(false); }
  if (JOB) renderJob(JOB);
  if (ONE.path) renderOnePage();
}
function toggleLang() {
  LANG = LANG === "th" ? "en" : "th";
  try { localStorage.setItem("lang", LANG); } catch {}
  applyLang();
}

// ------------------------------------------------------------------ helpers
const $ = (s, el = document) => el.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const num = n => Number(n || 0).toLocaleString(LANG === "th" ? "th-TH" : "en-US");
async function api(path, body) {
  let r;
  try {
    r = await fetch(path, body === undefined ? {} : {
      method: "POST", headers: { "Content-Type": "application/json", "X-ThaiOCR": "1" }, body: JSON.stringify(body),
    });
  } catch { throw new Error("offline"); }
  const j = await r.json().catch(() => ({ error: "HTTP " + r.status }));
  if (!r.ok || j.error) throw new Error(j.error || ("HTTP " + r.status));
  return j;
}
function errText(e) {
  const k = "e_" + String(e.message).split(":")[0];
  return T[LANG][k] ? t(k) : t("e_generic", { m: e.message });
}
let toastTimer;
function toast(msg, err = false) {
  const el = $("#toast");
  el.textContent = msg;
  el.className = "toast" + (err ? " err" : "");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.add("hidden"), err ? 6000 : 2500);
}
function dur(sec) {
  if (sec == null || !isFinite(sec)) return "–";
  if (sec < 60) return t("lt_min");
  const m = Math.round(sec / 60);
  if (m < 60) return t("min", { n: m });
  return t("hr_min", { h: Math.floor(m / 60), m: m % 60 });
}
function go(view) {
  document.querySelectorAll(".view").forEach(v => v.classList.add("hidden"));
  $("#v-" + view).classList.remove("hidden");
  window.scrollTo(0, 0);
  if (view === "home") refreshBanner();
}
const COLORS = ["#1f77b4", "#d6336c", "#2b8a3e", "#e67700", "#7048e8", "#0c8599", "#c2255c", "#5c940d", "#9c36b5", "#1971c2"];

// ------------------------------------------------------------------ one file
const ONE = { path: "", name: "", pages: 0, page: 0, res: {}, photo: false, busy: false };
function setupDrop() {
  const drop = $("#drop"), input = $("#oneFile");
  input.addEventListener("change", () => input.files[0] && uploadOne(input.files[0]));
  ["dragenter", "dragover"].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.add("over"); }));
  ["dragleave", "drop"].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.remove("over"); }));
  drop.addEventListener("drop", e => e.dataTransfer.files[0] && uploadOne(e.dataTransfer.files[0]));
  $("#onePhoto").addEventListener("change", () => { if (ONE.path) { ONE.res = {}; renderOnePage(); } });
}
async function uploadOne(file) {
  toast(t("uploading"));
  try {
    const r = await fetch("/api/upload", { method: "POST", headers: { "X-ThaiOCR": "1", "X-Filename": encodeURIComponent(file.name) }, body: file });
    const j = await r.json();
    if (!r.ok || j.error) throw new Error(j.error);
    Object.assign(ONE, { path: j.path, name: j.name, pages: j.pages, page: 0, res: {} });
    $("#oneResult").classList.remove("hidden");
    $("#oneName").textContent = j.name;
    renderOnePage();
  } catch (e) { toast(errText(e), true); }
  $("#oneFile").value = "";
}
function onePage(d) {
  const p = ONE.page + d;
  if (p < 0 || p >= ONE.pages) return;
  ONE.page = p;
  renderOnePage();
}
async function ocrOne(page) {
  const photo = $("#onePhoto").checked, model = $("#oneModel").value;
  const key = page + (photo ? "p" : "") + model;
  if (!ONE.res[key]) ONE.res[key] = await api("/api/ocr-page", { path: ONE.path, page, photo, model });
  return ONE.res[key];
}
async function renderOnePage() {
  if ($("#oneModel").value === "hand" && !HAND) {
    $("#oneModel").value = "print";
    $("#oneModel").dataset.wantHand = "1";
    renderHandPanel();
    toast(t("dl_needed"));
    if (!ONE.path) return;
  }
  const page = ONE.page;
  $("#onePageLbl").textContent = t("page_of", { a: page + 1, b: ONE.pages });
  $("#onePrev").disabled = page === 0;
  $("#oneNext").disabled = page >= ONE.pages - 1;
  const img = $("#oneImg");
  const src = `/api/page-image?path=${encodeURIComponent(ONE.path)}&page=${page}&w=1400`;
  if (img.dataset.src !== src) { img.src = src; img.dataset.src = src; $("#oneBoxLayer").innerHTML = ""; }
  $("#oneStatus").innerHTML = `<span class="spin"></span>${t($("#oneModel").value === "hand" ? "reading_hand" : "reading")}`;
  try {
    const r = await ocrOne(page);
    if (ONE.page !== page) return;
    $("#oneText").value = r.text;
    const photo = $("#onePhoto").checked;
    $("#oneStatus").textContent = (r.model === "hand" ? t("read_done_hand", { s: r.seconds ?? "–" })
      : t("read_done", { s: r.seconds ?? "–", n: r.n_lines })) + (photo ? t("read_photo_note") : "");
    drawOneBoxes();
    $("#legendTh").textContent = t("legend_th", { p: Math.round(flagThreshold() * 100) + "%" });
  } catch (e) { $("#oneStatus").textContent = errText(e); }
}
function drawOneBoxes() {
  const layer = $("#oneBoxLayer");
  layer.innerHTML = "";
  const photo = $("#onePhoto").checked;
  const r = ONE.res[ONE.page + (photo ? "p" : "") + $("#oneModel").value];
  if (!r || !$("#oneBoxes").checked || photo || !r.size) return;
  const [W, H] = r.size;
  for (const l of r.lines || []) {
    const xs = l.box.map(p => p[0]), ys = l.box.map(p => p[1]);
    const d = document.createElement("div");
    d.className = "lbox" + (r.model !== "hand" && l.confidence < flagThreshold() ? " warn" : "");
    d.style.left = (Math.min(...xs) / W * 100) + "%";
    d.style.top = (Math.min(...ys) / H * 100) + "%";
    d.style.width = ((Math.max(...xs) - Math.min(...xs)) / W * 100) + "%";
    d.style.height = ((Math.max(...ys) - Math.min(...ys)) / H * 100) + "%";
    d.title = `${Math.round(l.confidence * 100)}% · ${l.text}`;
    layer.appendChild(d);
  }
}
function copyOne() {
  const ta = $("#oneText");
  navigator.clipboard?.writeText(ta.value).then(() => toast(t("copied")), () => { ta.select(); document.execCommand("copy"); toast(t("copied")); });
}
async function downloadOne() {
  const parts = [];
  try {
    for (let p = 0; p < ONE.pages; p++) {
      $("#oneStatus").innerHTML = `<span class="spin"></span>${t("reading_page", { a: p + 1, b: ONE.pages })}`;
      const r = await ocrOne(p);
      const text = p === ONE.page ? $("#oneText").value : r.text;   // keep the person's edits
      parts.push(ONE.pages > 1 ? `──────── หน้า ${p + 1} / Page ${p + 1} ────────\n${text}` : text);
    }
  } catch (e) { toast(errText(e), true); return; }
  $("#oneStatus").textContent = "";
  const blob = new Blob(["\ufeff" + parts.join("\n\n") + "\n"], { type: "text/plain;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = ONE.name.replace(/\.[^.]+$/, "") + ".txt";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 5000);
}

// ------------------------------------------------------------------ batch wizard
const B = { folder: "", scan: null, step: 1, mode: "full", model: "print", pages: "all", photo: false, areas: [], sample: { path: "", page: 0, pages: 1 }, sel: -1 };
function startBatch() {
  if (JOB && ACTIVE.includes(JOB.state)) return go("progress");
  go("batch");
  toStep(B.step || 1);
}
function toStep(n) {
  if (n === 2 && !(B.scan && B.scan.n_docs)) return;
  if (n === 3) {
    setPages();   // read the choice from the screen, in case the browser restored the form after a refresh
    if (B.model !== "print" && !HAND) return toast(t("dl_needed"), true);
    if (B.mode === "areas" && !B.areas.length) return toast(t("e_no_areas"), true);
    if (B.mode === "areas" && B.areas.some(a => isLabel(a) && !(a.keys || "").trim())) return toast(t("e_no_keys"), true);
    if (B.pages === "") return toast(t("e_bad_pages"), true);
  }
  B.step = n;
  [1, 2, 3].forEach(i => {
    $("#step" + i).classList.toggle("hidden", i !== n);
    const li = document.querySelector(`.steps li[data-step="${i}"]`);
    li.classList.toggle("on", i === n);
    li.classList.toggle("done", i < n);
  });
  if (n === 2 && B.mode === "areas") loadSample();
  if (n === 3) {
    $("#o_txt_row").classList.toggle("hidden", B.mode === "areas");
    if (!$("#outdirIn").value) $("#outdirIn").value = B.scan.outdir;
    flagUI(false);
    estimate();
  }
  window.scrollTo(0, 0);
}
async function pickFolder() {
  try {
    const r = await api("/api/pick-folder", { title: t("s1_h") });
    if (r.path) { $("#folderIn").value = r.path; scanFolder(); }
  } catch (e) { toast(errText(e), true); }
}
async function scanFolder() {
  const folder = $("#folderIn").value.trim().replace(/^"|"$/g, "");
  if (!folder) return;
  $("#scanBox").innerHTML = `<div class="scan"><span class="spin"></span>${t("scanning")}</div>`;
  $("#next1").disabled = true;
  try {
    const r = await api("/api/scan", { folder, subfolders: $("#subfolders").checked });
    B.folder = folder;
    B.scan = r;
    $("#outdirIn").value = r.outdir;
    B.sample = { path: r.docs[0]?.path || "", page: 0, pages: r.docs[0]?.pages || 1 };
    renderScan();
  } catch (e) {
    B.scan = null;
    $("#scanBox").innerHTML = `<div class="note warn">${esc(errText(e))}</div>`;
  }
}
function renderScan() {
  const r = B.scan;
  if (!r) return;
  let h = `<div class="scan">`;
  if (!r.n_docs) h += `<div class="scan-big">${t("found_none")}</div>`;
  else {
    h += `<div class="scan-big">${t("found", { d: num(r.n_docs), p: num(r.n_pages) })}</div><div class="chips">`;
    for (const [k, v] of Object.entries(r.types)) h += `<span class="chip">${esc(k.toUpperCase())} · ${num(v)}</span>`;
    h += `</div>`;
  }
  h += `</div>`;
  if (r.n_bad) h += `<div class="note warn"><details><summary>${t("bad_files", { n: num(r.n_bad) })}</summary><ul>${r.bad.map(b => `<li>${esc(b.rel)}</li>`).join("")}</ul></details></div>`;
  if (r.previous) h += `<div class="note">${t("previous")}</div>`;
  $("#scanBox").innerHTML = h;
  $("#next1").disabled = !r.n_docs;
  const sel = $("#sampleSel");
  sel.innerHTML = r.docs.map(d => `<option value="${esc(d.path)}">${esc(d.rel)}${d.pages > 1 ? ` (${d.pages})` : ""}</option>`).join("");
  sel.value = B.sample.path;
}
let HAND = false;      // handwriting model installed?
let HAND_DL = false;   // llama-server is in the package, so the model can be downloaded
let DL = null, dlTimer = null;
const mb = n => (n / 2 ** 20 >= 1000 ? (n / 2 ** 30).toFixed(2) + " GB" : Math.round(n / 2 ** 20) + " MB");
function renderHandPanel() {
  const show = !HAND && HAND_DL;
  let h = "", err = false;
  if (show && DL) {
    const pct = DL.total ? Math.floor(DL.done / DL.total * 100) : 0;
    const bar = `<div class="bar"><div style="width:${pct}%"></div></div>`;
    if (DL.state === "downloading" || DL.state === "verifying") {
      const left = DL.speed > 0 ? (DL.total - DL.done) / DL.speed : null;
      h = `<b class="title">${t(DL.state === "verifying" ? "dl_verifying" : "dl_running")}</b>${bar}
        <div class="meta">${t("dl_meta", { a: mb(DL.done), b: mb(DL.total), s: DL.speed ? mb(DL.speed) : "–", t: dur(left) })}</div>
        <div class="row gap"><button onclick="handDl('cancel')">${t("dl_cancel")}</button></div>`;
    } else {
      err = DL.state === "error";
      const resume = DL.done > 0 && pct < 100;
      h = err ? `<b class="title">⚠ ${t("dl_err_title")}: ${t("dl_err_" + (DL.fail || "unknown"))}</b><div class="meta">${esc(DL.detail || "")}</div>`
              : `<b class="title">${t("dl_title")}</b><div>${DL.state === "cancelled" ? t("dl_cancelled") : resume ? t("dl_resume_desc", { p: pct }) : t("dl_desc")}</div>`;
      if (resume) h += bar;
      h += `<div class="row gap wrap"><button class="primary" onclick="handDl('start')">${err ? t("dl_retry") : resume ? t("dl_resume_btn") : t("dl_btn")}</button></div>`;
      h += `<details${err ? " open" : ""}><summary>${t("dl_manual")}</summary><p>${t("dl_manual_body", {
        u: esc(DL.page || "https://huggingface.co/typhoon-ai/typhoon-ocr2-0.8b-GGUF"), f1: esc((DL.files || [])[0] || ""),
        f2: esc((DL.files || [])[1] || ""), d: esc(DL.folder || "") })}</p>
        <button class="small-btn" onclick="handDl('open_folder')">📂 ${t("dl_open_folder")}</button></details>`;
    }
  }
  for (const id of ["#handPanel", "#oneHandPanel"]) {
    const el = $(id);
    el.innerHTML = h;
    el.classList.toggle("err", err);
    const want = show && (id === "#handPanel" || $("#oneModel").dataset.wantHand === "1");
    el.classList.toggle("hidden", !want);
  }
}
async function refreshHand() {
  try {
    DL = await api("/api/hand/status");
    if (DL.state === "done" && !HAND) {
      HAND = true;
      applyHandAvailability();
      toast(t("dl_done"));
    }
  } catch {}
  renderHandPanel();
  clearTimeout(dlTimer);
  if (DL && (DL.state === "downloading" || DL.state === "verifying")) dlTimer = setTimeout(refreshHand, 1000);
}
async function handDl(action) {
  try { DL = await api("/api/hand/download", { action }); } catch (e) { toast(errText(e), true); }
  refreshHand();
}
function setModel() {
  B.model = document.querySelector("[name=model]:checked").value;
  if (B.model !== "print" && !HAND) $("#handPanel").scrollIntoView({ block: "nearest", behavior: "smooth" });
}
function applyHandAvailability() {
  document.querySelectorAll("[name=model]").forEach(r => {
    const off = r.value !== "print" && !HAND && !HAND_DL;
    r.disabled = off;
    r.closest(".opt").classList.toggle("disabled", off);
  });
  $("#handMissing").classList.toggle("hidden", HAND || HAND_DL);
  renderHandPanel();
  const o = document.querySelector('#oneModel option[value="hand"]');
  if (o) o.disabled = !HAND && !HAND_DL;
  if (!HAND && !HAND_DL) { document.querySelector("[name=model][value=print]").checked = true; B.model = "print"; }
}
function setMode() {
  B.mode = document.querySelector("[name=mode]:checked").value;
  $("#areaEditor").classList.toggle("hidden", B.mode !== "areas");
  if (B.mode === "areas") { loadSample(); loadTemplates(); }
}
let pagesTimer;
function setPages() {
  const v = document.querySelector("[name=pages]:checked").value;
  if (v === "custom") {
    const s = $("#pagesCustom").value.trim();
    B.pages = /^(?:[\d\s,\-–—]|ถึง|to)+$/i.test(s) && /\d/.test(s) ? s : "";
  } else B.pages = v;
  clearTimeout(pagesTimer);   // show what the choice selects, so a wrong range is obvious before starting
  pagesTimer = setTimeout(async () => {
    const hint = $("#pagesHint");
    if (!B.scan || v === "all") return (hint.textContent = "");
    if (B.pages === "") return (hint.textContent = t("e_bad_pages"));
    try {
      const r = await api("/api/estimate", { pages: B.pages, photo: B.photo, speed: speed(), model: B.model });
      hint.textContent = t("pg_will", { p: num(r.pages), d: num(B.scan.n_docs) });
    } catch (e) { hint.textContent = errText(e); }
  }, 250);
}

// ---- sample page + area drawing
function setSample(path, page) {
  const d = B.scan.docs.find(x => x.path === path);
  B.sample = { path, page, pages: d ? d.pages : 1 };
  loadSample();
}
function samplePage(dlt) {
  const p = B.sample.page + dlt;
  if (p < 0 || p >= B.sample.pages) return;
  B.sample.page = p;
  loadSample();
}
function loadSample() {
  if (!B.sample.path) return;
  $("#samplePageLbl").textContent = t("page_of", { a: B.sample.page + 1, b: B.sample.pages });
  const src = `/api/page-image?path=${encodeURIComponent(B.sample.path)}&page=${B.sample.page}&w=1300`;
  const img = $("#areaImg");
  if (img.dataset.src !== src) { img.src = src; img.dataset.src = src; }
  B.areas.forEach(a => { delete a.result; });
  renderAreas();
}
function setupDrawing() {
  const stage = $("#areaStage");
  let drag = null;
  const pos = e => {
    const r = $("#areaImg").getBoundingClientRect();
    return { x: Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)), y: Math.min(1, Math.max(0, (e.clientY - r.top) / r.height)) };
  };
  stage.addEventListener("pointerdown", e => {
    if (e.button !== 0) return;
    const p = pos(e);
    const boxEl = e.target.closest(".abox");
    if (boxEl) {
      const i = +boxEl.dataset.i, a = B.areas[i];
      B.sel = i;
      drag = { kind: e.target.classList.contains("handle") ? "resize" : "move", i, start: p, orig: { ...a } };
    } else {
      B.areas.push({ name: t("area_default", { n: B.areas.length + 1 }), x: p.x, y: p.y, w: 0, h: 0 });
      B.sel = B.areas.length - 1;
      drag = { kind: "new", i: B.sel, start: p };
    }
    stage.setPointerCapture(e.pointerId);
    renderAreas();
    e.preventDefault();
  });
  stage.addEventListener("pointermove", e => {
    if (!drag) return;
    const p = pos(e), a = B.areas[drag.i];
    if (drag.kind === "new") {
      a.x = Math.min(p.x, drag.start.x); a.y = Math.min(p.y, drag.start.y);
      a.w = Math.abs(p.x - drag.start.x); a.h = Math.abs(p.y - drag.start.y);
    } else if (drag.kind === "move") {
      a.x = Math.min(1 - a.w, Math.max(0, drag.orig.x + p.x - drag.start.x));
      a.y = Math.min(1 - a.h, Math.max(0, drag.orig.y + p.y - drag.start.y));
    } else {
      a.w = Math.max(0.01, Math.min(1 - a.x, drag.orig.w + p.x - drag.start.x));
      a.h = Math.max(0.005, Math.min(1 - a.y, drag.orig.h + p.y - drag.start.y));
    }
    delete a.result;
    renderBoxes();
  });
  const end = () => {
    if (!drag) return;
    const a = B.areas[drag.i];
    if (drag.kind === "new") {
      if (a.w < 0.01 || a.h < 0.006) { B.areas.splice(drag.i, 1); B.sel = -1; }
      else { renderAreas(); const inp = document.querySelector(`#areaList [data-i="${drag.i}"] input`); inp && (inp.focus(), inp.select()); drag = null; return; }
    }
    drag = null;
    renderAreas();
  };
  stage.addEventListener("pointerup", end);
  stage.addEventListener("pointercancel", end);
  document.addEventListener("keydown", e => {
    if ((e.key === "Delete") && B.sel >= 0 && document.activeElement.tagName !== "INPUT" && !$("#areaEditor").classList.contains("hidden")) delArea(B.sel);
  });
}
const isLabel = a => a.type === "label";
const fieldOut = a => isLabel(a) ? { name: a.name, type: "label", keys: a.keys || "", first: !!a.first }
                                 : { name: a.name, x: a.x, y: a.y, w: a.w, h: a.h };
function renderBoxes() {
  $("#areaLayer").innerHTML = B.areas.map((a, i) => {
    const c = COLORS[i % COLORS.length];
    if (isLabel(a)) {   // keyword fields have no box of their own; after a test, show where the value was found
      if (!a.where) return "";
      const [x, y, w, h] = a.where;
      return `<div class="abox found" style="left:${x * 100}%;top:${y * 100}%;width:${w * 100}%;height:${h * 100}%;border-color:${c};background:${c}14">
        <span class="tag" style="background:${c}">🔎 ${esc(a.name)}</span></div>`;
    }
    return `<div class="abox${i === B.sel ? " sel" : ""}" data-i="${i}" style="left:${a.x * 100}%;top:${a.y * 100}%;width:${a.w * 100}%;height:${a.h * 100}%;border-color:${c};background:${c}1a">
      <span class="tag" style="background:${c}">${esc(a.name)}</span><span class="handle" style="background:${c}"></span></div>`;
  }).join("");
}
function renderAreas() {
  renderBoxes();
  $("#areaEmpty").classList.toggle("hidden", B.areas.length > 0);
  $("#areaList").innerHTML = B.areas.map((a, i) => {
    const c = COLORS[i % COLORS.length];
    const conf = a.conf != null ? ` <span class="hint">· ${Math.round(a.conf * 100)}%</span>` : "";
    const res = a.result === undefined ? `<div class="res empty">${t("not_tested")}</div>`
      : `<div class="res${a.result ? "" : " empty"}">${a.result ? esc(a.result) + conf : t(isLabel(a) ? "not_found" : "empty_result")}</div>`;
    const kw = isLabel(a) ? `<div class="kw"><input value="${esc(a.keys || "")}" placeholder="${esc(t("label_keys_ph"))}" oninput="B.areas[${i}].keys=this.value;delete B.areas[${i}].where">
        <label><input type="checkbox" ${a.first ? "checked" : ""} onchange="B.areas[${i}].first=this.checked"> ${t("label_first")}</label></div>` : "";
    return `<div class="arow${isLabel(a) ? " label" : ""}" data-i="${i}"><span class="dot" style="background:${c}"></span>
      <input value="${esc(a.name)}" placeholder="${esc(t("area_name_ph"))}" oninput="B.areas[${i}].name=this.value;renderBoxes()" onfocus="B.sel=${i};renderBoxes()">
      <button class="ghost danger small" title="✕" onclick="delArea(${i})">✕</button>
      <div class="kind">${t(isLabel(a) ? "label_kind" : "box_kind")}</div>${kw}${res}</div>`;
  }).join("");
}
function addLabelField() {
  B.areas.push({ name: t("area_default", { n: B.areas.length + 1 }), type: "label", keys: "", first: false });
  B.sel = -1;
  renderAreas();
  const row = document.querySelector(`#areaList [data-i="${B.areas.length - 1}"] .kw input`);
  row && row.focus();
}
function delArea(i) { B.areas.splice(i, 1); B.sel = -1; renderAreas(); }
function clearAreas() { if (B.areas.length && confirm(t("clear_q"))) { B.areas = []; B.sel = -1; renderAreas(); } }
async function testAreas() {
  if (!B.areas.length) return toast(t("e_no_areas"), true);
  if (B.areas.some(a => isLabel(a) && !(a.keys || "").trim())) return toast(t("e_no_keys"), true);
  const areas = B.areas.map((a, i) => ({ ...fieldOut(a), name: "a" + i }));
  B.areas.forEach(a => { a.result = "…"; delete a.conf; delete a.where; });
  renderAreas();
  try {
    const r = await api("/api/test-areas", { path: B.sample.path, page: B.sample.page, areas, photo: B.photo,
                                             model: B.model === "hand" ? "hand" : "print" });
    B.areas.forEach((a, i) => {
      a.result = r.fields["a" + i] || "";
      a.conf = r.fconf ? r.fconf["a" + i] : null;
      if (r.where && r.where["a" + i]) a.where = r.where["a" + i];
    });
  } catch (e) { B.areas.forEach(a => delete a.result); toast(errText(e), true); }
  renderAreas();
}
let TEMPLATES = [];
async function loadTemplates() {
  try { TEMPLATES = await api("/api/templates"); } catch { TEMPLATES = []; }
  $("#tplSel").innerHTML = `<option value="">${esc(t("tpl_use"))}</option>` +
    TEMPLATES.map((x, i) => `<option value="${i}">${esc(x.name)} (${x.areas.length})</option>`).join("");
}
function useTemplate(i) {
  if (i === "") return;
  B.areas = TEMPLATES[+i].areas.map(fieldOut);
  B.sel = -1;
  renderAreas();
  $("#tplSel").value = "";
}
async function saveTemplate() {
  if (!B.areas.length) return toast(t("e_no_areas"), true);
  const name = prompt(t("tpl_name_q"));
  if (!name) return;
  try {
    await api("/api/templates/save", { name, areas: B.areas.map(fieldOut) });
    toast(t("tpl_saved"));
    loadTemplates();
  } catch (e) { toast(errText(e), true); }
}

// ---- flagging settings (remembered on this computer)
const FLAG_DEFAULT = { threshold: 85, basis: "page", rename: true, suffix: "_ควรตรวจ", mark: true, copy: false, empty: true };
function loadFlag() {
  let f = {};
  try { f = JSON.parse(localStorage.getItem("flag") || "{}"); } catch {}
  return { ...FLAG_DEFAULT, ...f };
}
function readFlag() {
  return {
    threshold: +$("#flTh").value, basis: document.querySelector("[name=flBasis]:checked").value,
    rename: $("#flRename").checked, suffix: $("#flSuffix").value, mark: $("#flMark").checked,
    copy: $("#flCopy").checked, empty: $("#flEmpty").checked,
  };
}
function initFlag() {
  const f = loadFlag();
  $("#flTh").value = f.threshold;
  document.querySelector(`[name=flBasis][value="${f.basis}"]`).checked = true;
  $("#flRename").checked = f.rename; $("#flSuffix").value = f.suffix; $("#flMark").checked = f.mark;
  $("#flCopy").checked = f.copy; $("#flEmpty").checked = f.empty;
  flagUI(false);
}
function flagUI(save = true) {
  const f = readFlag(), areas = B.mode === "areas";
  $("#flThVal").textContent = f.threshold + "%";
  $("#flExplain").innerHTML = t(areas ? "fl_explain_areas" : "fl_explain_full", { p: f.threshold + "%" });
  $("#flBasisRow").classList.toggle("hidden", areas);
  const txt = !areas && $("#o_txt").checked;
  $("#flRenameRow").classList.toggle("hidden", !txt);
  $("#flMarkRow").classList.toggle("hidden", !txt);
  $("#flSuffix").disabled = !f.rename;
  const ex = (B.scan && B.scan.docs && B.scan.docs[0] ? B.scan.docs[0].rel : "invoice_01.pdf").replace(/^.*[\\/]/, "").replace(/\.[^.]+$/, "");
  const suf = f.suffix.replace(/[\\/:*?"<>|]/g, "");
  $("#flExample").innerHTML = txt && f.rename && suf ? t("fl_example", { a: esc(ex + ".txt"), b: esc(ex + suf + ".txt") }) : "";
  if (save) { try { localStorage.setItem("flag", JSON.stringify(f)); } catch {} }
}
const flagThreshold = () => loadFlag().threshold / 100;

// ---- step 3
async function pickOutdir() {
  try {
    const r = await api("/api/pick-folder", { title: t("s3_h2") });
    if (r.path) $("#outdirIn").value = r.path;
  } catch (e) { toast(errText(e), true); }
}
const speed = () => document.querySelector("[name=speed]:checked").value;
async function estimate() {
  try {
    const r = await api("/api/estimate", { pages: B.pages, photo: B.photo, speed: speed(), model: B.model });
    $("#summaryBox").innerHTML = t("summary", { p: num(r.pages), d: num(B.scan.n_docs), t: dur(r.seconds) })
      + ` <span class="hint">· ${t("using_cores", { n: r.workers })}</span>`;
  } catch (e) { $("#summaryBox").textContent = errText(e); }
}
async function startJob() {
  const body = {
    folder: B.folder, subfolders: $("#subfolders").checked, mode: B.mode, model: B.model, pages: B.pages, photo: B.photo,
    areas: B.areas.map(fieldOut),
    flag: (f => ({ ...f, threshold: f.threshold / 100 }))(readFlag()),
    outputs: { xlsx: $("#o_xlsx").checked, txt: $("#o_txt").checked && B.mode === "full", csv: $("#o_csv").checked, json: $("#o_json").checked },
    outdir: $("#outdirIn").value.trim(), speed: speed(),
  };
  try {
    JOB = await api("/api/job/start", body);
    go("progress");
    renderJob(JOB);
    poll();
  } catch (e) { toast(errText(e), true); }
}

// ------------------------------------------------------------------ progress
let JOB = null, pollTimer = null;
const ACTIVE = ["starting", "scanning", "loading", "running", "pausing", "paused", "stopping", "writing"];
function poll() {
  clearTimeout(pollTimer);
  api("/api/job/status").then(s => {
    if (s.state === "none") { JOB = null; return; }
    JOB = s;
    renderJob(s);
    if (ACTIVE.includes(s.state)) pollTimer = setTimeout(poll, 1000);
  }).catch(e => {
    if (e.message === "offline") toast(t("e_offline"), true);
    pollTimer = setTimeout(poll, 3000);
  });
}
function renderJob(s) {
  const active = ACTIVE.includes(s.state);
  const total = s.pages_total || 0, done = s.pages_done || 0;
  const pct = total ? Math.round(done / total * 1000) / 10 : (s.state === "done" ? 100 : 0);
  $("#pState").textContent = t("st_" + s.state);
  $("#pBar").style.width = pct + "%";
  $("#pBar").parentElement.classList.toggle("done", s.state === "done");
  $("#pPages").textContent = `${num(done)} / ${num(total)}`;
  $("#pEta").textContent = s.state === "done" ? "0" : (s.state === "running" ? dur(s.eta) : "–");
  $("#pRate").textContent = s.rate ? num(Math.round(s.rate)) : "–";
  let cur = "";
  if (s.state === "running" && s.current) cur = t("current", { f: s.current }) + (s.workers ? " · " + t("using_cores", { n: s.workers }) : "");
  if (s.state === "scanning" && s.message) cur = s.message;
  if (s.state === "done") cur = t("done_line", { p: num(total - (s.pages_skipped || 0)), t: dur(s.elapsed) });
  if (s.state === "stopped") cur = t("stopped_line");
  if (s.state === "failed") cur = s.message;
  $("#pCur").textContent = cur;

  const notes = [];
  if (s.pages_skipped) notes.push(t("resumed", { n: num(s.pages_skipped) }));
  const th = Math.round((s.threshold || 0.85) * 100) + "%";
  if (s.state === "done") notes.push(s.review ? t("review_line2", { n: num(s.review), d: num(s.review_docs || 0), p: th }) : t("review_none2", { p: th }));
  if (s.message && s.state === "done") notes.push(esc(s.message));
  $("#pResumed").innerHTML = notes.join("<br>");
  $("#pResumed").classList.toggle("hidden", !notes.length);

  const warn = [];
  if (s.error_count) warn.push(`<details><summary>${t("errors", { n: num(s.error_count) })}</summary><ul>${s.errors.map(x => `<li>${esc(x.file)} · ${x.page}: ${esc(x.error)}</li>`).join("")}</ul></details>`);
  if (s.bad_files?.length) warn.push(t("bad_skipped", { n: num(s.bad_files.length) }));
  $("#pErrors").innerHTML = warn.join("");
  $("#pErrors").classList.toggle("hidden", !warn.length);

  $("#pRunBtns").classList.toggle("hidden", !active || s.state === "writing");
  $("#pDoneBtns").classList.toggle("hidden", active);
  $("#pOpenXlsx").classList.toggle("hidden", !s.excel || !s.excel.endsWith(".xlsx"));
  $("#pOpenCheck").classList.toggle("hidden", !s.check_dir || !s.review);
  $("#pPause").innerHTML = ["paused", "pausing"].includes(s.state) ? t("resume") : t("pause");
  $("#pKeep").classList.toggle("hidden", !active);
}
async function jobCtl(action) {
  if (action === "pause" && JOB && ["paused", "pausing"].includes(JOB.state)) action = "resume";
  try { JOB = await api("/api/job/control", { action }); renderJob(JOB); poll(); } catch (e) { toast(errText(e), true); }
}
function stopJob() { if (confirm(t("stop_q"))) jobCtl("stop"); }
async function openPath(p) { try { await api("/api/open", { path: p }); } catch (e) { toast(errText(e), true); } }
function newJob() { B.step = 1; go("batch"); toStep(1); }
async function refreshBanner() {
  try {
    const s = await api("/api/job/status");
    const on = ACTIVE.includes(s.state);
    $("#jobBanner").classList.toggle("hidden", !on);
    if (on) { JOB = s; poll(); }
  } catch {}
}
async function quitApp() {
  const running = JOB && ACTIVE.includes(JOB.state);
  if (!confirm(running ? t("quit_job_q") : t("quit_q"))) return;
  try { await api("/api/quit", { force: true }); } catch {}
  document.body.innerHTML = `<div style="display:grid;place-items:center;height:100vh;font-size:22px;color:#5d6b7a">${t("closed")}</div>`;
}

// ------------------------------------------------------------------ start
setupDrop();
setupDrawing();
initFlag();
applyLang();
api("/api/info").then(i => { HAND = !!i.hand; HAND_DL = !!i.hand_download; applyHandAvailability();
  if (!HAND && HAND_DL) refreshHand(); }).catch(() => applyHandAvailability());
$("#o_txt").addEventListener("change", () => flagUI(false));
refreshBanner().then(() => { if (JOB && ACTIVE.includes(JOB.state)) go("progress"); });
