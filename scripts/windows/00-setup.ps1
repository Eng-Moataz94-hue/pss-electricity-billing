# إعداد لمرة واحدة على ويندوز. شغّله من جذر المشروع:  powershell -ExecutionPolicy Bypass -File scripts\windows\00-setup.ps1
# المتطلبات المثبتة مسبقًا: Python 3.10+ و Node 18+ و Mosquitto (المثبّت الرسمي).
$ErrorActionPreference = "Stop"
$root = (Resolve-Path "$PSScriptRoot\..\..").Path
Set-Location $root
if (-not (Test-Path "$root\.env")) { Write-Host "ضع ملف .env في جذر المشروع (فيه DATABASE_URL). لا يُنسخ إلى Git."; exit 1 }

python -m venv "$root\.venv"
& "$root\.venv\Scripts\python.exe" -m pip install --upgrade pip
& "$root\.venv\Scripts\python.exe" -m pip install -r "$root\backend\requirements.txt" -r "$root\mqtt-consumer\requirements.txt"
Push-Location "$root\web-dashboard"; npm install; Pop-Location

# كلمة مرور MQTT: تُولَّد وتُحفظ محليًا ولا تُطبع.
New-Item -ItemType Directory -Force "$root\.local-secrets" | Out-Null
$pwFile = "$root\.local-secrets\mqtt-password.txt"
if (-not (Test-Path $pwFile)) {
  $bytes = New-Object byte[] 18; [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
  [Convert]::ToBase64String($bytes).Replace("+","A").Replace("/","B").Replace("=","") | Out-File -Encoding ascii -NoNewline $pwFile
}
$mosq = "C:\Program Files\mosquitto"
if (-not (Test-Path "$mosq\mosquitto.exe")) { Write-Host "Mosquitto غير مثبّت: انظر project-docs\reference\demo-run.md"; exit 1 }
$pw = Get-Content $pwFile -Raw
$passwd = "$root\.local-secrets\mosquitto.passwd"
& "$mosq\mosquitto_passwd.exe" -b -c $passwd pss_mqtt $pw
@"
listener 1883 127.0.0.1
allow_anonymous false
password_file $passwd
persistence false
"@ | Out-File -Encoding ascii "$root\.local-secrets\mosquitto.conf"
Write-Host "تم الإعداد. شغّل scripts\windows\start-all.bat"
