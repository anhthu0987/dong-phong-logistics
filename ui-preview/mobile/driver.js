    function driverAction(stage) {
      advanceDemo(stage);
      renderDriver();
    }
    function renderDriver() {
      const el = id => document.getElementById('drv-' + id);
      const started = demoReached('started'), delivered = demoReached('delivered');
      const requested = demoReached('requested');
      el('status').textContent = demoReached('completed') ? 'Hoàn tất' : requested ? 'Chờ duyệt' : started ? 'Đang chạy' : 'Chưa bắt đầu';
      el('note').textContent = requested ? 'Yêu cầu hoàn tất đã được gửi đến người duyệt.' : delivered ? 'Đã xác nhận đủ bốn điểm. Bạn có thể gửi yêu cầu kết thúc chuyến.' : started ? 'Đã xác nhận ba điểm đầu. Điểm cuối cần giao đủ hàng và thu đủ cước.' : 'Phát hành chuyến từ kế hoạch, sau đó bắt đầu giao nhận.';
      el('plan').style.display = demoReached('released') ? 'none' : '';
      el('start').style.display = demoStage() === 'released' ? '' : 'none';
      el('load').textContent = delivered ? '0 / 300 kg' : started ? '160 / 300 kg' : '0 / 300 kg';
      el('tag').textContent = delivered ? 'Đã giao' : 'Chờ giao';
      el('epod-btn').disabled = !started || delivered;
      el('epod-btn').textContent = delivered ? 'Đã Submit · Đã thu 400.000 đ' : 'Submit xác nhận giao đủ 8 kiện và thu 400.000 đ';
      el('end-btn').disabled = !delivered || requested;
      el('end-btn').textContent = requested ? 'Đã gửi yêu cầu duyệt hoàn tất' : 'Gửi yêu cầu kết thúc chuyến';
      el('review').style.display = requested ? '' : 'none';
      document.querySelectorAll('.field-box .badge-green').forEach(tag => tag.textContent = started ? 'Xong' : 'Chờ thực hiện');
    }
    renderDriver();
