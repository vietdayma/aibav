with open("/home/deploy/aibavchat/client/alothanh/src/components/MainChat.tsx", "r") as f:
    content = f.read()

old = """                                                    const body = {
                                                      event_id: widgetData.event_id,
                                                      event_name: widgetData.event_name,
                                                      ho_va_ten: (document.getElementById(`event-reg-0-${msg.id}`) as any)?.value || '',
                                                      ma_sinh_vien: (document.getElementById(`event-reg-1-${msg.id}`) as any)?.value || '',
                                                      so_dien_thoai: (document.getElementById(`event-reg-2-${msg.id}`) as any)?.value || '',
                                                      email: (document.getElementById(`event-reg-3-${msg.id}`) as any)?.value || '',
                                                      lop_khoa_hoc: (document.getElementById(`event-reg-4-${msg.id}`) as any)?.value || '',
                                                    };
                                                    try {"""

new = """                                                    const body = {
                                                      event_id: widgetData.event_id,
                                                      event_name: widgetData.event_name,
                                                      ho_va_ten: (document.getElementById(`event-reg-0-${msg.id}`) as HTMLInputElement)?.value || '',
                                                      ma_sinh_vien: (document.getElementById(`event-reg-1-${msg.id}`) as HTMLInputElement)?.value || '',
                                                      so_dien_thoai: (document.getElementById(`event-reg-2-${msg.id}`) as HTMLInputElement)?.value || '',
                                                      email: (document.getElementById(`event-reg-3-${msg.id}`) as HTMLInputElement)?.value || '',
                                                      lop_khoa_hoc: (document.getElementById(`event-reg-4-${msg.id}`) as HTMLInputElement)?.value || '',
                                                    };
                                                    console.log('[EventReg] msg.id=', msg.id, 'body=', JSON.stringify(body));
                                                    if (!body.ho_va_ten || !body.ma_sinh_vien) {
                                                      alert('Vui lòng điền đầy đủ Họ tên và Mã sinh viên!');
                                                      btn.innerHTML = originalHTML;
                                                      btn.disabled = false;
                                                      return;
                                                    }
                                                    try {"""

if old in content:
    content = content.replace(old, new)
    with open("/home/deploy/aibavchat/client/alothanh/src/components/MainChat.tsx", "w") as f:
        f.write(content)
    print("Fixed!")
else:
    print("Target not found - already fixed or code changed")
