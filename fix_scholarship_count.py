path = '/home/deploy/aibavchat/server/routers/admin/scholarship_router.py'
with open(path, 'r') as f:
    content = f.read()

if 'db=None' not in content:
    # Thêm import và db param
    content = content.replace(
        'def serialize_scholarship(s: Scholarship) -> dict:',
        'from server.models.scholarship import ScholarshipApplication\n\ndef serialize_scholarship(s: Scholarship, db=None) -> dict:'
    )
    # Thay hardcoded count bằng truy vấn DB thực tế
    content = content.replace(
        '"applicants": s.applicant_count,',
        '"applicants": db.query(ScholarshipApplication).filter(ScholarshipApplication.scholarship_id == s.scholarship_id).count() if db else s.applicant_count,'
    )
    # Cập nhật các chỗ gọi hàm
    content = content.replace('serialize_scholarship(s)', 'serialize_scholarship(s, db)')
    content = content.replace('serialize_scholarship(sc)', 'serialize_scholarship(sc, db)')
    
    with open(path, 'w') as f:
        f.write(content)
    print("Fixed scholarship count!")
else:
    print("Already fixed!")
