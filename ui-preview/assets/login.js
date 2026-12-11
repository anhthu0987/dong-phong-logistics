const form = document.getElementById('auth-form');
const error = document.getElementById('auth-error');
let registering = false;

for (const [id, role] of Object.entries(portalRoles)) form.elements.role.add(new Option(role.label,id));
function setMode(create) {
  registering = create;
  const title = create ? 'Đăng ký' : 'Đăng nhập';
  document.getElementById('auth-title').textContent = title;
  document.getElementById('auth-submit').textContent = title;
  document.getElementById('auth-switch').textContent = create ? 'Đã có tài khoản? Đăng nhập' : 'Chưa có tài khoản? Đăng ký';
  document.getElementById('name-field').hidden = !create;
  document.getElementById('role-field').hidden = !create;
  form.elements.fullname.required = create;
  form.elements.password.minLength = create ? 8 : 1;
  form.elements.password.autocomplete = create ? 'new-password' : 'current-password';
  form.elements.password.value = '';
  error.textContent = create ? 'Dùng mật khẩu có ít nhất 8 ký tự.' : '';
}
document.getElementById('auth-switch').onclick = () => setMode(!registering);
form.onsubmit = event => {
  event.preventDefault();
  switchView(registering ? form.elements.role.value : 'admin');
};
