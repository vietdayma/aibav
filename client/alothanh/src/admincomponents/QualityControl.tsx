import React, { useEffect, useState } from "react";

const QualityControl: React.FC = () => {
  const [ragas, setRagas] = useState<any[]>([]);
  const [feedback, setFeedback] = useState<any[]>([]);

  useEffect(() => {
    //dulieuragas
    // fetch("/api/admin/ragas")
    //   .then(res => res.json())
    //   .then(data => setRagas(data));
    //danhgianguoidung
    // fetch("/api/admin/feedback")
    //   .then(res => res.json())
    //   .then(data => setFeedback(data));
  }, []);

  return (
    <div className="bg-white rounded-lg shadow p-4">
      <h2 className="font-semibold text-lg mb-2">Kiểm Soát Chất Lượng</h2>
      <div className="mb-2">
        <div className="font-medium">Bảng RAGAS</div>
        <ul className="text-sm list-disc ml-5">
          <li>Xu hướng điểm số</li>
          <li>Cảnh báo chất lượng thấp</li>
        </ul>
        {/* bieudo ragas */}
      </div>
      <div>
        <div className="font-medium">Phản Hồi Người Dùng</div>
        <ul className="text-sm list-disc ml-5">
          <li>Đánh giá (Rating)</li>
          <li>Bình luận</li>
        </ul>
        {/* feedback */}
      </div>
    </div>
  );
};

export default QualityControl;