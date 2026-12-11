import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;

void main() {
  runApp(const DongPhongDriverApp());
}

class DongPhongDriverApp extends StatelessWidget {
  const DongPhongDriverApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Đông Phong Tài xế',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorSchemeSeed: const Color(0xFF16A34A),
        scaffoldBackgroundColor: const Color(0xFFF8F9FB),
        useMaterial3: true,
      ),
      home: const DriverLoginScreen(),
    );
  }
}

class DriverLoginScreen extends StatefulWidget {
  const DriverLoginScreen({super.key});

  @override
  State<DriverLoginScreen> createState() => _DriverLoginScreenState();
}

class _DriverLoginScreenState extends State<DriverLoginScreen> {
  static const String _serverUrl = 'https://admin-pc.taild66954.ts.net';
  final _userCtrl = TextEditingController();
  final _passCtrl = TextEditingController();
  bool _loading = false;
  String? _error;

  String? _extractSid(String? setCookie) {
    if (setCookie == null) return null;
    final match = RegExp(r'sid=([^;]+)').firstMatch(setCookie);
    return match?.group(1);
  }

  Future<void> _login() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final uri = Uri.parse('$_serverUrl/api/method/login');
      final res = await http
          .post(uri, body: {'usr': _userCtrl.text.trim(), 'pwd': _passCtrl.text})
          .timeout(const Duration(seconds: 10));
      if (!mounted) return;
      if (res.statusCode == 200) {
        final data = jsonDecode(res.body) as Map<String, dynamic>;
        final sid = _extractSid(res.headers['set-cookie']) ?? '';
        final usr = _userCtrl.text.trim();
        final userRes = await http.get(
          Uri.parse('$_serverUrl/api/resource/User/${Uri.encodeComponent(usr)}'),
          headers: {if (sid.isNotEmpty) 'Cookie': 'sid=$sid', 'Accept': 'application/json'},
        ).timeout(const Duration(seconds: 8));
        if (userRes.statusCode == 200) {
          final userData = (jsonDecode(userRes.body)['data'] as Map<String, dynamic>?) ?? {};
          final roles = (userData['roles'] as List<dynamic>? ?? [])
              .map((r) => (r['role'] ?? '').toString().toLowerCase())
              .toSet();
          if (!roles.contains('driver') && !roles.contains('dp driver')) {
            if (mounted) setState(() => _error = 'Tài khoản này không có quyền Tài xế.');
            return;
          }
        }
        if (!mounted) return;
        Navigator.of(context).pushReplacement(
          MaterialPageRoute(
            builder: (_) => DriverTripsScreen(
              driverName: (data['full_name'] as String?) ?? usr,
              serverUrl: _serverUrl,
              sid: sid,
            ),
          ),
        );
        return;
      }
      setState(() => _error = 'Sai tài khoản hoặc mật khẩu (${res.statusCode}).');
    } catch (_) {
      if (mounted) {
        setState(() => _error = 'Không kết nối được $_serverUrl. Kiểm tra mạng hoặc Tailscale.');
      }
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 400),
              child: Card(
                elevation: 0,
                color: Colors.white,
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(16),
                  side: const BorderSide(color: Color(0xFFECEEF2)),
                ),
                child: Padding(
                  padding: const EdgeInsets.all(24),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      Row(
                        children: [
                          Container(
                            width: 44,
                            height: 44,
                            decoration: BoxDecoration(
                              color: const Color(0xFF16A34A),
                              borderRadius: BorderRadius.circular(12),
                            ),
                            child: const Icon(Icons.local_shipping_rounded, color: Colors.white),
                          ),
                          const SizedBox(width: 12),
                          const Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text('Đông Phong Tài xế', style: TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
                              Text('Đăng nhập hệ thống điều phối', style: TextStyle(fontSize: 12, color: Color(0xFF6B7280))),
                            ],
                          ),
                        ],
                      ),
                      const SizedBox(height: 20),
                      TextField(
                        controller: _userCtrl,
                        decoration: const InputDecoration(labelText: 'Email / Tài khoản tài xế', border: OutlineInputBorder()),
                      ),
                      const SizedBox(height: 12),
                      TextField(
                        controller: _passCtrl,
                        obscureText: true,
                        decoration: const InputDecoration(labelText: 'Mật khẩu', border: OutlineInputBorder()),
                      ),
                      if (_error != null) ...[
                        const SizedBox(height: 12),
                        Text(_error!, style: const TextStyle(color: Color(0xFFDC2626), fontSize: 12.5)),
                      ],
                      const SizedBox(height: 18),
                      FilledButton(
                        onPressed: _loading ? null : _login,
                        child: _loading
                            ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                            : const Text('Đăng nhập'),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class DriverTripsScreen extends StatefulWidget {
  const DriverTripsScreen({
    super.key,
    required this.driverName,
    required this.serverUrl,
    required this.sid,
  });

  final String driverName;
  final String serverUrl;
  final String sid;

  @override
  State<DriverTripsScreen> createState() => _DriverTripsScreenState();
}

class _DriverTripsScreenState extends State<DriverTripsScreen> {
  bool _loading = true;
  String? _error;
  List<Map<String, dynamic>> _trips = [];

  Map<String, String> get _headers => {
        if (widget.sid.isNotEmpty) 'Cookie': 'sid=${widget.sid}',
        'Accept': 'application/json',
      };

  @override
  void initState() {
    super.initState();
    _loadTrips();
  }

  Future<void> _loadTrips() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final uri = Uri.parse(
        '${widget.serverUrl}/api/resource/Delivery%20Trip'
        '?fields=["name","vehicle","status","departure_time"]'
        '&filters=[["status","in",["Scheduled","In Transit"]]]'
        '&order_by=modified%20desc&limit_page_length=20',
      );
      final res = await http.get(uri, headers: _headers).timeout(const Duration(seconds: 10));
      if (!mounted) return;
      if (res.statusCode == 200) {
        final body = jsonDecode(res.body) as Map<String, dynamic>;
        final data = (body['data'] as List<dynamic>? ?? []).cast<Map<String, dynamic>>();
        setState(() => _trips = data);
      } else {
        setState(() => _error = 'Không tải được danh sách chuyến (${res.statusCode}).');
      }
    } catch (_) {
      if (mounted) setState(() => _error = 'Lỗi kết nối máy chủ.');
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _startTrip(String tripName) async {
    try {
      final uri = Uri.parse('${widget.serverUrl}/api/resource/Delivery%20Trip/${Uri.encodeComponent(tripName)}');
      final res = await http.put(
        uri,
        headers: {..._headers, 'Content-Type': 'application/json'},
        body: jsonEncode({'status': 'In Transit'}),
      );
      if (!mounted) return;
      if (res.statusCode == 200) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Đã bắt đầu chuyến $tripName')));
        _loadTrips();
      } else {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Chưa bắt đầu được chuyến (${res.statusCode})')));
      }
    } catch (_) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Lỗi kết nối khi bắt đầu chuyến')));
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        backgroundColor: const Color(0xFF16A34A),
        foregroundColor: Colors.white,
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(widget.driverName, style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w700)),
            const Text('Danh sách chuyến được phân công', style: TextStyle(fontSize: 11.5, color: Colors.white70)),
          ],
        ),
        actions: [
          IconButton(icon: const Icon(Icons.refresh_rounded), onPressed: _loadTrips),
          IconButton(
            icon: const Icon(Icons.logout_rounded),
            onPressed: () {
              Navigator.of(context).pushReplacement(MaterialPageRoute(builder: (_) => const DriverLoginScreen()));
            },
          ),
        ],
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _error != null
              ? Center(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Text(_error!, style: const TextStyle(color: Color(0xFFDC2626))),
                      const SizedBox(height: 12),
                      FilledButton(onPressed: _loadTrips, child: const Text('Thử lại')),
                    ],
                  ),
                )
              : _trips.isEmpty
                  ? const Center(child: Text('Chưa có chuyến nào được phân công.'))
                  : RefreshIndicator(
                      onRefresh: _loadTrips,
                      child: ListView.builder(
                        padding: const EdgeInsets.all(16),
                        itemCount: _trips.length,
                        itemBuilder: (ctx, i) {
                          final t = _trips[i];
                          final name = (t['name'] ?? '').toString();
                          final vehicle = (t['vehicle'] ?? 'Chưa gắn xe').toString();
                          final status = (t['status'] ?? '').toString();
                          final inTransit = status == 'In Transit';
                          return Card(
                            elevation: 0,
                            margin: const EdgeInsets.only(bottom: 12),
                            color: Colors.white,
                            shape: RoundedRectangleBorder(
                              borderRadius: BorderRadius.circular(14),
                              side: const BorderSide(color: Color(0xFFECEEF2)),
                            ),
                            child: Padding(
                              padding: const EdgeInsets.all(16),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Row(
                                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                    children: [
                                      Text(name, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 15)),
                                      Container(
                                        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                                        decoration: BoxDecoration(
                                          color: inTransit ? const Color(0xFFECFDF5) : const Color(0xFFFFFBEB),
                                          borderRadius: BorderRadius.circular(999),
                                        ),
                                        child: Text(
                                          status,
                                          style: TextStyle(
                                            fontSize: 11.5,
                                            fontWeight: FontWeight.w600,
                                            color: inTransit ? const Color(0xFF16A34A) : const Color(0xFFD97706),
                                          ),
                                        ),
                                      ),
                                    ],
                                  ),
                                  const SizedBox(height: 6),
                                  Text('Xe: $vehicle', style: const TextStyle(fontSize: 13, color: Color(0xFF374151))),
                                  if (!inTransit) ...[
                                    const SizedBox(height: 12),
                                    SizedBox(
                                      width: double.infinity,
                                      child: FilledButton.icon(
                                        onPressed: () => _startTrip(name),
                                        icon: const Icon(Icons.play_arrow_rounded),
                                        label: const Text('Bắt đầu chuyến'),
                                      ),
                                    ),
                                  ],
                                ],
                              ),
                            ),
                          );
                        },
                      ),
                    ),
    );
  }
}
