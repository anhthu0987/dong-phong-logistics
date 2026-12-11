# Chạy thử Đông Phong Logistics trên ERPNext v16

## Demo chính · Từ báo giá theo km đến hoàn tất chuyến

Dự kiến 15–25 phút. Mở [cổng Logistics](http://localhost:8086/logistics) bằng tài khoản điều phối có quyền báo giá và duyệt chuyến. Mở [lịch trình tài xế](http://localhost:8086/logistics?view=driver) bằng tài khoản tài xế trong cửa sổ riêng tư. Mã báo giá, đơn, kế hoạch và chuyến phát sinh mới ở mỗi lần chạy. Ghi lại bốn mã này để theo dõi đúng hồ sơ. Dùng tài khoản thử nghiệm trên site local. Bấm xác nhận hoặc ghi sổ trong demo sẽ tạo chứng từ thật trên site đó.

| Thông tin nhập | Giá trị trên site đã kiểm tra |
|---|---|
| Công ty | Công ty Phân phối Đông Phong |
| Khách và dịch vụ | Bao bì An Phú · VC-BAO-BI-CARTON |
| Điểm lấy | Kho trung chuyển Hai Bà Trưng-Shipping |
| Điểm giao | Điểm nhận hàng Cây Điệp-Shipping |
| Hàng | 3 kiện × 20 kg/kiện = 60 kg |
| Xe và tài xế | 51D-386.72 (300 kg) · Trần Quang Minh (HR-DRI-2026-00001). Kiểm tra xe và tài xế còn trống trong khung giờ demo. |

### 1. Nhập yêu cầu và chốt cước

1. Mở [Tạo báo giá](http://localhost:8086/logistics?view=sales&create=1). Chọn khách, công ty, hai địa chỉ và dịch vụ trong bảng. Nhập **3** ở số kiện, **20** ở khối lượng mỗi kiện.
2. Bấm **Tính cước theo km**. Với biểu FT-00003 và dữ liệu hiện tại, kết quả là **0,643 km · 60 kg · 132.500 đ trước thuế**. Phần vận chuyển chạm sàn 100.000 đ, cộng 6.000 đ xử lý 3 kiện rồi chia 0,8.
3. Bấm **Lưu báo giá nháp**. Mở báo giá vừa lưu, bấm **Xác nhận báo giá**, sau đó **Ghi nhận khách đã đồng ý**. Kiểm tra có nút tạo đơn. Để thử nhánh từ chối, kiểm tra trước khi ghi nhận khách đồng ý: hệ thống phải chặn tạo đơn.
4. Để giải thích cách tính theo km, mở [Biểu cước](http://localhost:8086/logistics?view=tariffs) ở tab khác. Tính thử **30 km, 3 kiện, 60 kg** sẽ được **330.000 đ**. Giữ nguyên các hệ số khi trình bày để kết quả ở bước 2 có thể lặp lại.

### 2. Tạo đơn và lập chuyến

1. Từ báo giá đã được đồng ý, chọn **Tạo đơn vận chuyển**. Kiểm tra tổng **60 kg** và cước đã chốt. Điền người gửi, người nhận và điện thoại thử. Trong bước địa chỉ, chọn **Hẻm 179 Hai Bà Trưng** và **Đường Cây Điệp** từ danh sách gợi ý. Form đơn dùng địa chỉ đường phố; kiểm tra thông báo địa chỉ đã xác minh.
2. Chọn thu cước khi giao. Đặt cả hai khung giờ từ thời điểm demo tới khoảng bốn giờ sau, thời gian làm hàng **5 phút/điểm**. Xác nhận đơn. Kết quả mong đợi: đơn đã Submit, chờ phân chuyến.
3. Mở [Kế hoạch vận chuyển](http://localhost:8086/logistics?view=planning), chọn **Lập kế hoạch mới**, thêm đơn vừa tạo, xe và tài xế ở bảng trên. Chọn kho Hai Bà Trưng làm điểm xuất phát. Đặt giờ xuất phát khoảng **10 phút sau thời điểm hiện tại** và kết thúc sau khi giao xong. Giờ xuất phát phải còn ở tương lai lúc duyệt.
4. Lưu rồi bấm **Tính phương án**. Tải lại khi tác vụ nền hoàn tất. Chỉ bấm **Duyệt và phát hành chuyến** khi trạng thái là **Ready**. Phương án phải có điểm lấy trước điểm giao, tải sau điểm lấy **60 kg**, sau điểm giao **0 kg**. Ghi lại mã chuyến.
5. Nếu không ra phương án, kiểm tra khung giờ, tọa độ, lịch xe/tài xế và tình trạng bảo dưỡng. Nếu đã qua giờ khởi hành khi duyệt, lập lại lịch ở tương lai.

### 3. Tài xế giao hàng và điều phối đối chiếu

1. Trong cửa sổ tài xế, chọn đúng mã chuyến, bấm **Bắt đầu chuyến**. Điều phối mở [Theo dõi chuyến](http://localhost:8086/logistics?view=tracking) và chọn cùng mã.
2. Ở điểm lấy, ghi nhận người bàn giao, thời điểm thực tế, lấy **3 kiện**, còn chờ **0** rồi xác nhận. Kết quả phải là **60 kg trên xe**.
3. Ở điểm giao, nhập người nhận, giao đủ **3 kiện**, còn chờ **0**, chọn tiền mặt và nhập số thu đúng theo cước trên đơn. Với dữ liệu trên và không có thuế hoặc chiết khấu bổ sung, số thu là **132.500 đ**. Có thể đính kèm ảnh biên nhận thử.
4. Kiểm tra tải còn **0 kg**. Tài xế gửi yêu cầu hoàn tất, quản trị mở chuyến và duyệt. Trạng thái cuối phải là **Completed**. Tài xế không tự duyệt hoàn tất.
5. Nếu muốn trình diễn kế toán, mở đơn để lập hóa đơn cước và mở phiếu giao để hạch toán khoản đã thu, sau đó mở [Kế toán và đối soát](http://localhost:8086/logistics?view=accounts). Trước khi ghi sổ, đối chiếu đúng mã chuyến, khách, quỹ và số thực thu. Thu tiền trên phiếu giao và hạch toán khoản thu là hai bước riêng.

### 4. Nhánh GPS và tái tối ưu

Đơn một điểm lấy, một điểm giao ở trên phù hợp để trình diễn quy trình. Để **thấy đổi thứ tự**, cần chuyến có ít nhất hai điểm còn lại có thể hoán đổi hợp lệ. Dùng hai đơn, hoặc chuẩn bị riêng một chuyến thử. Theo [hướng dẫn simulator GPS](GPS_INTEGRATION.md), cấp các điểm GPS cho đúng xe và đúng mã chuyến **In Transit**. APK hiện chỉ hiển thị lịch trình; việc mở APK không phát sinh vị trí.

Kết quả mong đợi: xe chỉ lệch tuyến nhưng vẫn kịp giờ thì giữ tuyến. Khi GPS còn mới, xác nhận lệch tuyến hoặc dừng lâu và ETA dự báo trễ, hệ thống tìm phương án tốt hơn. Nếu áp dụng được, web và app hiển thị lý do, thời điểm đổi và thứ tự mới. Dừng simulator sẽ dẫn đến cảnh báo mất tín hiệu sau ngưỡng giám sát.

### Biên bản kiểm tra ngày 11/12/2026

- 40 bài Python của ứng dụng, 8 bài của optimizer và 4 bộ JavaScript đạt. Đã chạy các bài tích hợp vận chuyển, lập kế hoạch, GPS, sự cố, giám sát và kế toán trên MariaDB. Dữ liệu nghiệp vụ thử được rollback.
- Trên Edge đã mở 13 màn hình nghiệp vụ, 20 danh sách DocType từ menu và 11 trang chi tiết có bản ghi. Đã bấm tính thử biểu cước và tính báo giá thực tế. Kiểm tra từng trang ở đây là mở trang và phát hiện lỗi JavaScript; các thao tác ghi nghiệp vụ được kiểm tra riêng.
- Đã chạy một chuỗi qua các hàm của cổng web từ báo giá trên tới đơn 60 kg, cước 132.500 đ, tính tuyến OSRM/OR-Tools, duyệt phát hành và bắt đầu chuyến. Luồng xác nhận giao/hoàn, thu cước, duyệt hoàn tất và hạch toán được chạy trong các bài tích hợp riêng.
- Đã kiểm tra sửa biểu cước, chặn lưu phiên bản cũ, thêm/sửa địa chỉ, bảo dưỡng giữ xe và nghiệm thu trả xe. Hai hàng đợi short/long đều chạy được tác vụ. Bài kiểm tra lập kế hoạch gọi solver thật; chưa bấm chờ toàn bộ chuỗi hàng đợi từ trình duyệt.
- Với hai đơn và cảnh báo/vị trí GPS mô phỏng, solver thật cùng cơ sở dữ liệu đã đổi thứ tự, giảm từ **1 điểm trễ 309 giây xuống 0**. Chưa chạy một chuyến GPS ngoài đường hay xác nhận trên điện thoại vật lý. Android build debug thành công.
- Hai bài test cũ được cập nhật: lịch thanh toán trong báo giá mẫu lập kế hoạch và cách tạo chuyến mẫu cho bộ test quy tắc xe. Kiểm tra phát hành bắt buộc qua kế hoạch vẫn chạy ở bài tích hợp riêng.

---

Phần dưới dùng bộ chứng từ và giá nhập tay trước khi có biểu cước theo km. Dùng phần trên để demo luồng báo giá hiện tại.

## Kịch bản cũ · Hai đơn theo báo giá nhập tay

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
