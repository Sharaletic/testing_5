# ============================================================
# Смоук-тесты Subscription Manager API (ПР3, часть 2)
#
# Требуется работающий сервер в ДРУГОМ терминале:
#   cd backend  ->  uvicorn app.main:app --reload
#
# Запуск этого скрипта (из папки backend):
#   powershell -ExecutionPolicy Bypass -File .\smoke.ps1
#
# Примечание: повторный запуск без перезапуска сервера даст на
# шаге 1 ошибку 400 "Email already exists" - это нормально.
# Для чистого прогона перезапусти сервер (Ctrl+C, снова uvicorn).
# ============================================================

$base = "http://127.0.0.1:8000/api/v1"

function Invoke-Smoke {
    param([string]$Method, [string]$Path, [string]$Body, [hashtable]$Headers)
    try {
        if ($Body) {
            $resp = Invoke-RestMethod -Method $Method -Uri "$base$Path" -ContentType "application/json" -Headers $Headers -Body $Body
        }
        else {
            $resp = Invoke-RestMethod -Method $Method -Uri "$base$Path" -Headers $Headers
        }
        $resp | ConvertTo-Json -Depth 5
        Write-Host "[HTTP OK]" -ForegroundColor Green
    }
    catch {
        $code = $_.Exception.Response.StatusCode.value__
        Write-Host "[HTTP $code]" -ForegroundColor Yellow
        if ($_.ErrorDetails.Message) { Write-Host $_.ErrorDetails.Message }
    }
}

Write-Host "=== 1. Регистрация: POST /auth/register (ожидается 201) ===" -ForegroundColor Cyan
Invoke-Smoke -Method Post -Path "/auth/register" -Body '{"email":"ivanov@test.com","password":"password123"}'

Write-Host "=== 2. Авторизация: POST /auth/login, получение JWT (ожидается 200) ===" -ForegroundColor Cyan
$token = (Invoke-RestMethod -Method Post -Uri "$base/auth/login" -ContentType "application/json" -Body '{"email":"ivanov@test.com","password":"password123"}').access_token
if ($token) {
    Write-Host "{""access_token"": ""$token"", ""token_type"": ""bearer""}"
    Write-Host "[HTTP OK]" -ForegroundColor Green
}
else {
    Write-Host "Токен не получен, продолжать нет смысла." -ForegroundColor Red
    exit 1
}

$auth = @{ Authorization = "Bearer $token" }

Write-Host "=== 3. Создание подписки Spotify, week, 100 (ожидается 201) ===" -ForegroundColor Cyan
Invoke-Smoke -Method Post -Path "/subscriptions" -Headers $auth -Body '{"title":"Spotify","amount":100.0,"period":"week","start_date":"2026-01-01"}'

Write-Host "=== 4. Создание подписки Netflix, month, 300 (ожидается 201) ===" -ForegroundColor Cyan
Invoke-Smoke -Method Post -Path "/subscriptions" -Headers $auth -Body '{"title":"Netflix","amount":300.0,"period":"month","start_date":"2026-01-01"}'

Write-Host "=== 5. Аналитика за январь (ожидается 200 и total_expenses = 800.0) ===" -ForegroundColor Cyan
Invoke-Smoke -Method Get -Path "/analytics/expenses?date_from=2026-01-01&date_to=2026-01-31" -Headers $auth

Write-Host "=== 6. Неверный период day (ожидается 400, Invalid period) ===" -ForegroundColor Cyan
Invoke-Smoke -Method Post -Path "/subscriptions" -Headers $auth -Body '{"title":"X","amount":10.0,"period":"day"}'

Write-Host "=== 7. Некорректный диапазон дат: date_from > date_to (ожидается 400) ===" -ForegroundColor Cyan
Invoke-Smoke -Method Get -Path "/analytics/expenses?date_from=2026-02-01&date_to=2026-01-01" -Headers $auth

Write-Host "=== 8. Выход: POST /auth/logout (ожидается 200, токен отзывается) ===" -ForegroundColor Cyan
Invoke-Smoke -Method Post -Path "/auth/logout" -Headers $auth

Write-Host "=== 9. Повторное использование отозванного токена (ожидается 401, Token revoked) ===" -ForegroundColor Cyan
Invoke-Smoke -Method Get -Path "/auth/me" -Headers $auth

Write-Host ""
Write-Host "=== Готово. Сверь с отчетом: 201 / 200 / 201 / 201 / 200 (800.0) / 400 / 400 / 200 / 401 ===" -ForegroundColor Green
