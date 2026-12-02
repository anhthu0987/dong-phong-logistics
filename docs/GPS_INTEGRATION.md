# Tích hợp GPS với luồng vận tải — bước 4

## Phạm vi đã nối

- `Delivery Trip` là khóa chung của bản đồ, lịch sử GPS và trang tài xế. Không suy ra tuyến từ chuyến được tạo mới nhất của một xe.
- Fleet Map cho chọn chuyến đã Submit; mở từ phiếu chuyến hoặc lịch trình tài xế giữ đúng mã chuyến. Các điểm giữ `idx`, phân biệt Pickup / Delivery / Return. Thiếu tọa độ được báo rõ và không vẽ đường nối bỏ qua điểm.
- Vị trí mới nhất và lịch sử chỉ lấy GPS của chuyến đã chọn, kể cả hai chuyến dùng chung xe. Hiển thị thời gian vị trí cuối; từ 2 phút trở lên hoặc chuyến đã kết thúc được ghi là dữ liệu cũ/chuyến không chạy.
- Trang tài xế dùng `completion.start_trip`, mở form `Delivery Confirmation` dùng `get_stop_details` và cùng validate/on_submit với form chuyến, rồi gọi `completion.request_completion`. Admin duyệt bằng luồng hiện có. Có thể mở lại phiếu Draft đang nhập hoặc xem phiếu đã Submit.
- API GPS `complete_delivery_stop` cũ luôn từ chối. GPS không cập nhật `visited`, hàng trên xe hoặc Completed.
- API nhận GPS kiểm tra quyền, xe–chuyến và trạng thái In Transit. Nguồn tin không ghi mã chuyến từ simulator/điều phối được gắn khi xe có đúng một chuyến đang chạy; không có chuyến thì lưu vị trí xe không gắn chuyến; nhiều chuyến thì từ chối. Tài xế luôn phải gửi mã chuyến của mình.
- Quyền GPS Log được giới hạn cả API tùy chỉnh và truy cập DocType. Bỏ quyền đọc chung `All`; simulator chỉ gửi qua API chuyên dụng.
- Redis giữ vị trí theo chuyến; chống bản tin trùng/xung đột. Bản tin cũ không ghi lùi vị trí mới trong Redis/Vehicle. V16 có service `gps-flusher` ghi MariaDB mỗi 3 giây, scheduler phút là dự phòng.

## Cách sử dụng

1. Tải lại trình duyệt bằng Ctrl+Shift+R sau khi cập nhật.
2. Mở Workspace **DP Tracking and POD** → **Lịch trình tài xế** hoặc `/app/driver-gps` bằng tài khoản tài xế. Chọn chuyến đã Submit được phân cho mình.
3. Bấm **Bắt đầu chuyến**. Tại từng điểm bấm **Ghi nhận lấy/giao/trả**, điền thời điểm thực tế, số lượng, người giao/nhận, cước và ảnh/chứng từ nếu có; Lưu rồi Submit.
4. Quay lại Lịch trình tài xế (trang tự tải lại), kiểm tra hàng trên xe. Bấm **Gửi yêu cầu hoàn tất**. Admin mở phiếu chuyến và duyệt theo luồng cũ.
5. Mở **Bản đồ theo chuyến** hoặc `/app/fleet-map`, chọn đúng chuyến. Bấm **Lịch sử GPS** để vẽ tối đa 3.000 điểm mới nhất của riêng chuyến đó.
6. Chuyến cũ Completed dùng để xem lại. Để kiểm thử bắt đầu/lấy/giao, tạo chuyến mới đã Submit. Chưa có GPS hoặc tọa độ điểm thì bản đồ sẽ thông báo thiếu dữ liệu, không tự tạo tọa độ.

## Kiểm thử

Chạy trong thư mục bench sites (v16), bằng Python của bench:

```powershell
docker exec -w /home/frappe/frappe-bench/sites logistics-erpnext-v16-backend-1 /home/frappe/frappe-bench/env/bin/python ../apps/dp_dispatch/tests/gps_transport_integration.py
```

Bài kiểm thử dùng MariaDB thật, Redis namespace riêng, dữ liệu nghiệp vụ rollback sau chạy. Bao gồm GPS cùng xe/khác chuyến, quyền API và DocType, thứ tự lấy–giao, bản tin cũ/trùng/xung đột, API cũ bị chặn, chuyến Completed bị chặn gửi GPS; đồng thời chạy lại toàn bộ acceptance vận tải (thu cước, hàng trên xe, trả hàng, duyệt hoàn tất). Không gửi SMS/email hay hạch toán thanh toán.

Kết quả chạy lưu tại `docs/gps-integration-results.json`. Ngày 09/11/2026 đã thao tác trên trình duyệt bằng tài khoản tài xế: bắt đầu chuyến, mở bản đồ/lịch sử GPS, lập và Submit phiếu lấy/giao, gửi yêu cầu hoàn tất; sau đó dùng admin gửi duyệt. Kết quả cuối xác nhận trực tiếp từ database vì công cụ trình duyệt bị tắt trước lần chụp cuối.

## Ranh giới với các bước sau

- Nét đứt trên bản đồ là **sơ đồ thứ tự điểm**, chưa phải hình dạng tuyến đường đã được Maps API tính. Không dùng sơ đồ này để kết luận lệch tuyến.
- Vị trí mới được đẩy qua Socket.IO; polling 3 giây chỉ là dự phòng khi mất kết nối. Snapshot 30 giây đối soát trạng thái chuyến/quyền và gia hạn theo dõi.
- Thiết bị GPS TCP Listener, xác thực thiết bị phần cứng, phát hiện lệch tuyến, AI/OR-Tools, phê duyệt tái tối ưu và Zalo/SMS là các phần tiếp theo trong kiến trúc, chưa nằm trong lần nối bước 4.
- Nguồn GPS hiện có là HTTP API/simulator. Trang tài xế phục vụ thao tác giao nhận, không tự thu vị trí điện thoại.


## Nghiệm thu simulator và giao diện ngày 09/11/2026

- Đã backup, build và migrate stack v16; giữ nguyên dữ liệu site.
- Chuyến `MAT-DT-2026-00002`, đơn `DP-DO-2026-00002`, xe `51D-728.46`, tài xế Trần Quang Minh, khách Bao bì Nam Phước.
- Simulator có sẵn gửi 20/20 điểm qua HTTP API bằng tài khoản có role DP GPS Simulator; flusher lưu đủ 20 GPS Log. Vị trí cuối: 10.9804, 106.6519. Bản đồ và đường lịch sử hiển thị đúng chuyến.
- Phiếu lấy `DP-DC-2026-00003`: 40 kiện / 240 kg. Phiếu giao `DP-DC-2026-00004`: giao đủ, ghi nhận cước 600.000 VND. Hai phiếu đều Submit.
- Kết quả cuối: chuyến Completed/Approved, hàng trên xe 0 kg, đơn Delivered/Paid. Đây là dữ liệu dựng để nghiệm thu; không phát sinh thanh toán hay hạch toán thực tế.
- Tài khoản API tạm đã vô hiệu hóa, thu hồi key và xóa cấu hình bí mật sau kiểm tra.
- Các lỗi đã sửa: thiếu metadata Page khiến migration thay JS bằng trang mẫu; nhận nhầm namespace L là Leaflet đã tải; Client Script bị nạp trùng; Deferred không hỗ trợ finally; route mặc định không nạp hàng nguồn; yêu cầu hoàn tất làm mất trạng thái In Transit.
- Kiểm thử hồi quy giao diện: `node erpnext-local/dispatch-app/tests/test_frontend_regressions.js`. Bộ GPS/vận tải và 4 bài kiểm thử simulator đều đạt sau sửa.
- Lỗi Socket.IO Invalid origin được xử lý ở bản realtime tiếp theo: Nginx giữ Origin thực, websocket xác thực qua backend:8000 trong Docker. Kết quả riêng của bản realtime xem mục dưới và gps-realtime-results.json.


## Bước 4 — GPS realtime theo kiến trúc hệ thống

Phạm vi thống nhất: chưa chọn thiết bị/giao thức, dùng simulator có sẵn. Mục 10
trong luồng nghiệp vụ tổng thể mô tả thiết bị/TCP Listener tương lai; hiện tại
simulator gọi HTTP API. Không gọi đây là nghiệm thu thiết bị GPS thật.

```text
Simulator → Nginx → Frappe GPS API → Redis Queue (vị trí mới nhất + buffer)
                                     ├→ Tracking/POD → Redis Pub/Sub → Socket.IO → Nginx → Web
                                     └→ gps-flusher → MariaDB / GPS Log
Web → Frappe Tracking/POD: đăng ký xem chuyến, snapshot, lịch sử và ePOD
```

- **Tracking/POD:** `dp_tracking_and_pod/realtime.py` sở hữu đăng ký theo dõi và
  phát vị trí. API ingest cũ giữ tương thích simulator; `tracking.py` cung cấp
  snapshot theo chuyến. GPS không tự xác nhận điểm dừng hoặc hoàn tất chuyến.
- **Realtime Service:** dùng service `websocket` của Frappe, sự kiện riêng
  `dp_gps_position`; không dựng thêm server Socket.IO trùng chức năng.
- **Phân quyền:** POST `dp_dispatch.dp_tracking_and_pod.realtime.watch_trip` kiểm
  tra quyền đọc chuyến. Đăng ký hết hạn sau 90 giây; mỗi lần phát kiểm tra lại
  tài khoản enabled, role, phân công và quyền DocType. Phát vào room của từng
  user, không phát tới toàn bộ Desk hay tin tưởng mã chuyến từ client.
- **Độ mới:** chỉ bản tin mới nhất được đẩy; bản trùng không đẩy lại, bản đến muộn
  vẫn lưu lịch sử nhưng không làm vị trí nhảy lùi. Client bỏ bản khác chuyến/xe
  và bản cũ hơn vị trí đang vẽ. Sau 2 phút hoặc chuyến đã kết thúc, ghi rõ dữ liệu cũ.
- **Mất kết nối:** polling 3 giây dự phòng; reconnect đăng ký lại và lấy snapshot
  bù tin bị lỡ. Khi đang kết nối, vị trí được vẽ trực tiếp từ sự kiện, không đợi
  snapshot 30 giây. Snapshot đối soát quyền/trạng thái, không phải chu kỳ GPS chính.
- **Triển khai:** Nginx chuyển tiếp Origin thực để Frappe kiểm tra cùng nguồn.
  Service websocket gọi `http://backend:8000` để xác thực trong mạng Docker,
  mang `X-Frappe-Site-Name` cho tenant. Không tắt kiểm tra Origin. Local vẫn ở
  HTTP 8086; HTTPS/WSS 443 và firewall Ubuntu trong sơ đồ là cấu hình triển khai
  máy chủ, chưa được thay bằng tuyên bố đã triển khai trên máy Windows local.
- **Kiểm thử:** `tests/gps_realtime_socket.js` kiểm tra WebSocket thật qua Nginx,
  Origin sai, tài khoản ngoài phạm vi, simulator, mất kết nối/snapshot/reconnect.
  `tests/test_realtime_map.js` kiểm tra cập nhật marker theo sự kiện và fallback.
  `tests/gps_transport_integration.py` kiểm tra quyền, lease hết hạn/thu hồi,
  trùng/cũ và vòng đời lấy–giao–duyệt. Cấu hình token cho bài socket phải là file
  riêng ngoài Git; vô hiệu hóa tài khoản tạm sau chạy.

### Kết quả xác minh local ngày 09/11/2026

- WebSocket thật qua Nginx: simulator gửi 60 điểm, MariaDB lưu đủ 60;
  nhận trực tiếp 40 điểm, 20 điểm lúc ngắt kết nối được bù bằng snapshot.
  Kết nối lại thành công; tài khoản ngoài phạm vi nhận 0 sự kiện; Origin sai bị chặn.
- Chuyến `MAT-DT-2026-00003` hoàn tất lấy–giao, duyệt `Completed/Approved`,
  hàng trên xe về 0 kg. Tài khoản kiểm thử tạm đã bị vô hiệu hóa.
- 29 kiểm tra GPS và 24 kiểm tra vận chuyển đạt; 4 kiểm tra simulator đạt.
  Kiểm tra JavaScript marker/fallback/reconnect và hồi quy giao diện đạt.
- Báo cáo: `docs/gps-realtime-results.json`, `docs/gps-integration-results.json`.
  Chưa kiểm tra trực quan bản realtime mới trong trình duyệt do quyền điều khiển
  trình duyệt bị tắt; kiểm thử Socket.IO là kết nối mạng thật, kiểm thử marker là VM.

### Kiểm tra trực quan ngày 01/12/2026

Đã đăng nhập trình duyệt và phát hiện handshake Engine.IO polling cùng nguồn
có thể không gửi Origin. Nginx nay dùng scheme/host của request khi Origin vắng,
giữ nguyên Origin nếu có; không bỏ kiểm tra xác thực của Frappe. Bản sửa nằm
trong image và đã tạo lại frontend. `tests/gps_origin_handshake.js` kiểm tra
polling thiếu Origin tới bước xác thực và Origin khác nguồn vẫn bị từ chối.

Chuyến MAT-DT-2026-00004 gửi 20 điểm từ tuyến simulator qua HTTP API. Đã quan sát
marker xanh tự di chuyển và timestamp đổi từ 14:44:37 sang 14:44:43 không tải lại
trang, với trạng thái “Trực tiếp · Socket.IO”. Sau khi hoàn tất lấy–giao và duyệt,
trình duyệt hiển thị Completed, marker xám và đường lịch sử GPS. Sau khi tạo lại
frontend, trạng thái Socket.IO vẫn kết nối. Đây là dữ liệu mô phỏng, không phải
thiết bị GPS thật. Kết quả này bổ sung phần kiểm thử trình duyệt còn thiếu ngày 09/11.

### Tọa độ và tuyến dự kiến

Từ Delivery Order, dùng **Tọa độ điểm lấy / Tọa độ điểm giao** để mở Address.
Nhập vĩ độ/kinh độ của vị trí nhận hàng, kiểm tra rồi đánh dấu **Đã kiểm tra tọa
độ dùng lập tuyến**. Thay tọa độ trong form sẽ bỏ dấu xác nhận để kiểm tra lại.
Backend từ chối tọa độ thiếu, 0/0, không hữu hạn hoặc ngoài phạm vi khi lập kế hoạch.
Tọa độ xuất phát xe cũng phải hợp lệ và được xác nhận.

Khi duyệt Transport Plan, tọa độ được chép vào Delivery Stop. Tracking dùng
snapshot của kế hoạch đã duyệt, nên thay Address sau đó không làm điểm dừng nhảy
sang vị trí khác. Bản đồ vẽ tuyến OSRM đã lưu bằng màu tím, lịch sử GPS bằng màu
xanh dương; chỉ dùng nét đứt khi chưa có tuyến đường. Không tự tính lại tuyến theo
vị trí xe. Chuyến cũ không có kế hoạch/tọa độ giữ nguyên cảnh báo thiếu dữ liệu.

OSRM dùng mạng đường OpenStreetMap và tốc độ theo profile; đây là tuyến dự kiến,
không phải tình hình giao thông trực tiếp hay bảo đảm mọi hạn chế riêng cho xe tải.

Máy local hiện dùng bộ dữ liệu **TP.HCM và vùng lân cận** (bbox kinh độ
105.5–107.5, vĩ độ 10–11.7), cắt từ file Việt Nam bằng osmium `complete_ways`.
Hai lần dựng toàn Việt Nam bị Docker OOM với giới hạn RAM 5/6 GiB. File nguồn
quốc gia vẫn được giữ nguyên. Chạy `Prepare-OSRM.ps1 -Dataset hcm-region` để dựng
lại bộ dữ liệu local. Máy đủ bộ nhớ có thể dùng `-Dataset vietnam` và đặt
`OSRM_DATASET=vietnam` trong môi trường Compose rồi tạo lại service `osrm`.
Không mặc định coi dữ liệu local là phủ toàn Việt Nam.

Nghiệm thu 01/12/2026: 8 kiểm tra tích hợp OSRM/OR-Tools/Frappe đạt
(`docs/test-reports/gps-route-planning.json`), gồm chặn tọa độ sai và giữ tọa độ
theo snapshot sau khi Address thay đổi. Kế hoạch `DP-PLAN-2026-00002` phát hành
chuyến `MAT-DT-2026-00006` ở Scheduled để xem tuyến. Đây là dữ liệu nghiệp vụ mô
phỏng; không hạch toán giao dịch thật. Form đơn mở được Address qua nút tọa độ;
bản đồ đã được kiểm tra trực quan tuyến tím và marker lấy/giao.

### Mất tín hiệu, lưu cục bộ và gửi bù (01/12/2026)

Simulator lưu mỗi bản tin vào SQLite trước khi gửi; chỉ xóa sau ACK `success`
hoặc `ignored`. Giữ nguyên `source_event_id` và thời điểm đo khi thử lại, kể cả
sau khi khởi động lại tiến trình. Khi có mạng, gửi điểm mới nhất trước rồi gửi
bù lịch sử; điểm đến muộn không kéo vị trí hiện tại lùi lại. Giới hạn bộ đệm
100.000 điểm cho mỗi đích/chuyến, đầy thì báo lỗi thay vì âm thầm xóa dữ liệu.

Phân biệt mất mạng và mất GNSS: mất mạng nhưng còn tọa độ hợp lệ thì lưu cục bộ;
không có fix GNSS thì không tạo tọa độ giả. Server chỉ biết chưa nhận điểm mới,
không tự kết luận xe đang trong hầm. Bản đồ giữ vị trí cuối cùng, ghi dữ liệu cũ
sau 120 giây và ngắt nét lịch sử qua khoảng trống hơn 60 giây. Có tọa độ mới thì
cập nhật realtime và gỡ cảnh báo ở lần giám sát tiếp theo (khoảng 10 giây).

Giám sát hiện tại còn có lệch tuyến OSRM trên 200 m liên tục 30 giây với ít nhất
3 điểm; dừng trong bán kính 50 m từ 10 phút. Tại điểm lấy/giao, cho phép thời gian
phục vụ cộng 5 phút, tối thiểu 10 phút. Dữ liệu mất tín hiệu không dùng để kết
luận dừng lâu/lệch tuyến. Cảnh báo là trạng thái tư vấn, không tự sửa kế hoạch.

Config simulator hỗ trợ `offline_points` (chỉ số từ 1: có fix nhưng không gửi),
`no_fix_points` (không sinh fix), `buffer_path` và `replay_only: true` để gửi lại
queue còn tồn. Còn bản tin chưa ACK thì CLI trả mã 2. Lỗi xác thực vẫn giữ queue.
Chuyến Completed chỉ nhận `buffered=1` có thời điểm đo nằm trong thời gian thực
hiện chuyến và vẫn kiểm tra quyền; không phát lại vị trí live. Lịch sử lưu thời
điểm đo riêng với thời gian server lưu (`received_at`, lấy từ creation).

Tham khảo cơ chế [offline buffering của Traccar](https://www.traccar.org/client-configuration/)
và phân biệt mất kết nối/GNSS trong [Teltonika tracking settings](https://wiki.teltonika-gps.com/view/ATC700_Tracking_settings).

Nghiệm thu trên chuyến MAT-DT-2026-00006: quan sát cảnh báo mất tín hiệu trong
trình duyệt; gửi bù 3 điểm, queue về 0; bản tin trùng bị bỏ qua và vị trí mới nhất
không bị ghi đè. Socket.IO cập nhật thời gian mới và cảnh báo tự biến mất không
tải lại trang. Chuyến sau đó hoàn tất theo luồng lấy/giao/duyệt. Kiểm thử tích
hợp GPS và nghiệp vụ đạt tại `docs/test-reports/gps-offline-integration.json`.

### Các tích hợp tiếp theo

### Bảng giám sát điều phối (01/12/2026)

Vào **Điều phối và quản lý chuyến → Giám sát điều phối**. Chỉ System Manager/
Fleet Manager được truy cập; API còn áp dụng quyền đọc Delivery Trip. Bảng chỉ
liệt kê chuyến In Transit, có tìm kiếm xe/chuyến/tài xế và lọc mất tín hiệu,
lệch tuyến, dừng lâu hoặc tất cả chuyến cần chú ý. Nút **Mở bản đồ** chọn đúng
chuyến; **Mở chuyến** đưa về hồ sơ nghiệp vụ để điều phối xem và xử lý.

Cảnh báo tới bằng Socket.IO trong phòng người dùng với watch 90 giây. Snapshot
mỗi 15 giây gia hạn watch, bổ sung chuyến mới, loại chuyến hoàn tất và làm dự
phòng khi mất kết nối. Không có kết quả giám sát mới trong 45 giây thì ghi rõ
chưa thể kết luận, không hiển thị như chuyến bình thường. Tối đa 500 chuyến,
có thông báo khi vượt giới hạn. Bảng tình trạng GPS được bổ sung hồ sơ xử lý cảnh báo riêng như mô tả bên dưới.

Kiểm thử `test_dispatch_monitor.js` đạt: cập nhật phục hồi, bỏ sự kiện sai xe/cũ,
bộ lọc, trạng thái giám sát cũ, chọn đúng bản đồ và loại chuyến hoàn tất.
`dispatch_monitor_integration.py` đạt trên Frappe: cảnh báo/cache/watch riêng,
loại Completed, chặn Guest và tài xế. Fixture rollback, không giữ dữ liệu thử.
Đã kiểm tra lối vào từ workspace và giao diện trong trình duyệt; tại thời điểm
kiểm tra không có chuyến In Transit nên giao diện thực hiển thị trạng thái trống.

### Các tích hợp tiếp theo

TCP Listener (framing/decoder/heartbeat/ACK), xác thực thiết bị và mapping thiết
bị–xe chờ giao thức cụ thể. Giám sát lệch tuyến dùng tuyến OSRM đã duyệt;
nét đứt nối điểm không được dùng để kết luận lệch tuyến.
Mobile App riêng và Zalo/SMS không thuộc lần bổ sung tọa độ này.
Không để nhánh nhận GPS chờ AI hay tự thay đổi kế hoạch được duyệt.

### Tiếp nhận và xử lý cảnh báo (01/12/2026)

Trong Giám sát điều phối, phần **Theo dõi xử lý cảnh báo** giữ cả hồ sơ của
chuyến đã hoàn tất. Nhấn **Chi tiết / xử lý** để tiếp nhận, ghi chú và đánh dấu
đã xử lý. Phải tiếp nhận trước khi đóng; ghi chú và đóng phải có nội dung tối đa
4.000 ký tự. Hồ sơ đã đóng không nhận sửa ghi chú qua API xử lý.

GPS Incident lưu một hồ sơ cho mỗi lần điều kiện xuất hiện. Quét lặp không tạo
hồ sơ mới; điều kiện kết thúc rồi xuất hiện lại tạo lần mới. Lịch sử lưu thao tác,
người thực hiện, thời gian server và ghi chú. Sự kiện tự động hiển thị Hệ thống.
Trạng thái Open/Acknowledged/Resolved độc lập với condition_active: nhân viên
đóng hồ sơ không che cảnh báo GPS còn tồn tại; mất cảnh báo không tự đóng công
việc. Lần kiểm tra không còn thấy điều kiện hoặc chuyến kết thúc sẽ ghi sự kiện
kết thúc điều kiện; đây không phải xác nhận nguyên nhân thực tế đã được giải quyết.

Chỉ System Manager/Fleet Manager có quyền xử lý. Các thao tác khóa cùng chuyến
để tránh hai người đồng thời tiếp nhận. Lịch sử lưu MariaDB, không phụ thuộc TTL
cache. Bảng tải hồ sơ mỗi 15 giây và ngay sau thao tác; trạng thái GPS vẫn qua
Socket.IO. Có bộ lọc chưa xử lý/tất cả/đã xử lý. Tra cứu đầy đủ tại **Điều phối
và quản lý chuyến → Lịch sử xử lý cảnh báo**, lọc theo Delivery Trip.

Nghiệm thu: gps_incidents_integration.py kiểm tra vòng đời, chống trùng, điều
kiện tái xuất hiện, ghi chú bắt buộc, lịch sử và chặn Guest/tài xế; transaction
rollback sau kiểm thử. test_dispatch_monitor.js kiểm tra dialog, nội dung lịch
sử được escape, ghi chú bắt buộc và gửi thao tác tiếp nhận. Giao diện local đã
hiển thị phần xử lý mới; không giữ hồ sơ giả để lấp trạng thái trống.
