# دست باز مدل (Open Agent)

## ابزار پویا
- `install_tool_code(name, code, description)` → فایل در `workspace/user_tools/` + ثبت زنده در TOOLS
- `reload_user_tools` / `list_user_tools`
- بعد از نصب، در چت با Agent قابل فراخوانی است؛ برای دکمه دائمی UI یک‌بار Restart بهتر است

## فایل و کد
- `write_project_file` / `read_project_file` (workspace یا `root:...`)

## سیستم
- `shell_run` — با تأیید (needs_approval)

## وب
- `http_get` — دریافت URL

مدل باید JSON بدهد:
`{"tool":"install_tool_code","arguments":{"name":"mytool","code":"def run(**k):\n    return {'ok':True}"}}`
