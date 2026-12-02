# Demo điều phối hai đơn bằng xe 300 kg

Hai khách cần giao tổng cộng 400 kg. Người trình bày lập báo giá, cho OR-Tools tính thứ tự lấy/giao, theo dõi tài xế rồi đối chiếu 1.000.000 đồng tiền cước với số thực thu.

## Chuẩn bị

Mở ERPNext v16 bằng hai phiên trình duyệt riêng. Đăng nhập tài khoản điều phối ở cửa sổ thường và tài xế Trần Quang Minh ở cửa sổ ẩn danh. Chuẩn bị ảnh biên nhận để đính kèm. [Hướng dẫn truy cập và đăng nhập](../TAI_KHOAN_VA_HUONG_DAN.md)

| Dữ liệu | A | B |
|---|---|---|
| Khách hàng | Bao bì An Phú | Thương mại Minh An |
| Dịch vụ | VC-BAO-BI-CARTON | VC-BAO-BI-CARTON |
| Số lượng × kg mỗi kiện | 12 × 20 = 240 kg | 8 × 20 = 160 kg |
| Đơn giá × số kiện | 50.000 × 12 = 600.000 đ | 50.000 × 8 = 400.000 đ |
| Người gửi → người nhận (minh họa) | Nguyễn Hoài An → Lê Thanh Hương | Trần Minh Anh → Phạm Thu Hà |
| Điểm lấy → điểm giao | Đồng Khởi → Bình Thạnh | Kho trung chuyển Hai Bà Trưng → Điểm nhận hàng Cây Điệp |

**Điểm bắt đầu trên site đã chuẩn bị ngày 02/12/2026.** A có báo giá SAL-QTN-2026-00008 đã được khách đồng ý. B có báo giá SAL-QTN-2026-00009 và đơn DP-DO-2026-00008 đã Submit, với khung giờ 08:00–18:00 ngày 03/12/2026. Mở chứng từ kiểm tra trạng thái trước buổi trình bày. Nếu chạy ngày khác hoặc đơn đã lên chuyến, tạo bộ chứng từ mới theo ngày diễn. Các mã trên thuộc cơ sở dữ liệu của site đã chuẩn bị. Trên site mới, tạo hai khách bằng Customer → New, chuẩn bị dịch vụ, xe và tài xế rồi thực hiện bước 1 cho từng khách.

## 1. Từ yêu cầu báo giá đến hai đơn vận chuyển

1. Trong **Quotation → New**, chọn **Quotation To = Customer**, chọn khách và thêm dòng dịch vụ theo bảng. Nhập số lượng, đơn giá, khối lượng mỗi đơn vị và đơn vị Kg. Kiểm tra tổng cước rồi **Save → Submit**.
2. Khi khách chấp nhận, tích **Khách hàng đã đồng ý báo giá** và lưu. Ngay đầu phiếu chọn **Tác vụ → Tạo đơn vận chuyển**. Với báo giá A đã chuẩn bị, bắt đầu ngay tại nút này.
3. Trên đơn điền tên, điện thoại người gửi/nhận, địa chỉ, thành phố Hồ Chí Minh và quốc gia Vietnam. Chọn người nhận trả cước lúc giao. **Trên đơn A nhập 20 kg mỗi kiện** vì báo giá A đã chuẩn bị đang ghi 6 kg. Trước khi Submit, kiểm tra tổng 240 kg và cước 600.000 đ.
4. Điền khung giờ lấy/giao cùng ngày, ví dụ 08:00–18:00, thời gian phục vụ 5 phút mỗi điểm. Hai đơn cần có khung giờ phù hợp với giờ xe chạy. Nếu đã dùng đơn B chuẩn bị sẵn, lấy mã đó để lập kế hoạch.
5. Sau khi Submit, mở **Tọa độ điểm lấy** và **Tọa độ điểm giao** trên từng đơn. Kiểm tra đúng địa chỉ liên kết, nhập vĩ độ và kinh độ rồi tích **Đã kiểm tra tọa độ dùng lập tuyến** và lưu.

| Điểm | Vĩ độ | Kinh độ |
|---|---:|---:|
| A · Đồng Khởi | 10.776900 | 106.700900 |
| A · Bình Thạnh | 10.800700 | 106.711700 |
| B · Hẻm 179 Hai Bà Trưng | 10.785137 | 106.694455 |
| B · Cây Điệp | 10.788662 | 106.698358 |

## 2. Tính phương án và phát hành chuyến

Trong **Transport Plan → New**, chọn công ty, hai mã đơn đã Submit, xe **51D-386.72** tải trọng 300 kg và tài xế **Trần Quang Minh**. Chọn giờ xuất phát và hạn về phù hợp với cả hai đơn. Lấy tọa độ Đồng Khởi ở bảng trên làm điểm xuất phát rồi xác nhận tọa độ. **Save → Tính phương án**, tải lại biểu mẫu để xem kết quả.

Khi trạng thái là **Ready**, chỉ vào thứ tự bốn điểm, giờ đến và tải trên xe sau mỗi điểm. Nếu lấy cả hai lô cùng lúc, xe sẽ chở 400 kg, vượt tải 100 kg. Hãy cho người xem thấy chặng nào xe giao lô thứ nhất trước khi lấy lô tiếp theo. Bấm **Duyệt và phát hành chuyến**, mở **Chuyến đã phát hành** và ghi lại mã chuyến.

## 3. Theo dõi và giao nhận

1. Ở cửa sổ tài xế, mở đúng mã chuyến rồi bấm **Bắt đầu chuyến**. Ở cửa sổ điều phối, chọn **GPS → Xem bản đồ GPS** để xem tuyến đã duyệt.
2. Nếu trình bày vị trí trực tiếp, chuẩn bị tài khoản API cho simulator và cấu hình đúng xe, mã chuyến mới, địa chỉ site và đường dẫn máy chủ. Khởi chạy khi chuyến đã **In Transit**. Simulator đi theo tập tọa độ cấu hình trong chương trình. Kiểm tra đường mô phỏng trước khi dùng để diễn giải cảnh báo lệch tuyến. [Hướng dẫn GPS](GPS_INTEGRATION.md)
3. Tài xế chọn **Ghi nhận giao/hoàn hàng** lần lượt theo thứ tự điểm đã duyệt. Tại điểm lấy, nhập số kiện thực lấy. Tại điểm giao, nhập người nhận, số kiện giao đủ và tiền mặt đã thu (A 600.000 đ, B 400.000 đ). Đính kèm ảnh biên nhận vào phiếu giao, lưu rồi Submit. Ghi lý do trong ghi chú nếu thao tác ngoài khung giờ.
4. Khi đủ bốn điểm và hàng trên xe còn **0 kg**, tài xế bấm **Gửi yêu cầu kết thúc chuyến**. Điều phối mở đúng phiếu để xem ảnh, kiểm tra tiền thu rồi chọn **Duyệt hoàn tất chuyến**. Kiểm tra trạng thái **Completed**.

## 4. Hạch toán và đối soát

Với mỗi đơn, chọn **Kế toán → Lập / mở hóa đơn cước**, chọn chuyến vừa hoàn tất, kiểm tra số tiền rồi Submit hóa đơn. Mở phiếu giao có tiền thu, chọn **Kế toán → Hạch toán tiền thực thu**, chọn quỹ tiền mặt phù hợp và Submit phiếu thanh toán.

Mở **Đối soát doanh thu và chi phí**, lọc theo mã chuyến. Với hai đơn giao đủ, không thêm thuế hay chiết khấu, kết quả cần thấy là **tổng cước 1.000.000 đ, đã hạch toán thu 1.000.000 đ và công nợ còn 0 đ**. Trước buổi trình bày, thử thao tác đính kèm ảnh bằng tài khoản tài xế và mở lại đúng ảnh bằng tài khoản điều phối.
