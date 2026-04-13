# Xiaohongshu — 小红书用户注册时间查询

通过**小红书号**（如 `123456789`）查询该账号的注册时间。

Query a Xiaohongshu (REDnote) user's **account registration time** by their **小红书号** (RedId, e.g. `123456789`).

---

## 原理 / How it works

1. 通过小红书号在小红书 API 中搜索用户，获取其内部 UID。  
   Search for the user by their 小红书号 via the Xiaohongshu API to retrieve the internal UID.

2. 小红书内部 UID 采用 **MongoDB ObjectID** 格式（24 位十六进制字符串）。  
   The internal UID follows the **MongoDB ObjectID** format (24-character hex string).

3. ObjectID 前 4 字节即为 Unix 时间戳（精确到秒），由此得出注册时间。  
   The first 4 bytes of an ObjectID encode the Unix timestamp in seconds, giving the registration time.

---

## 安装依赖 / Installation

```bash
pip install -r requirements.txt
```

---

## 使用方法 / Usage

### 1. 准备 Cookie（必要）/ Prepare cookies (required)

小红书 API 需要登录态 Cookie。请在浏览器中登录小红书，打开开发者工具，复制以下 Cookie 字段保存为 `cookies.json`：

The Xiaohongshu API requires an authenticated session. Log in via your browser, open DevTools → Application → Cookies, and save the relevant cookies to `cookies.json`:

```json
{
    "web_session": "your_web_session_value",
    "a1": "your_a1_value"
}
```

### 2. 查询注册时间 / Query registration time

```bash
python xhs_registration_time.py 123456789
```

示例输出 / Sample output:

```
[信息] 已从 'cookies.json' 加载 Cookie。

正在查询小红书号 '123456789' 的注册时间…
Querying registration time for 小红书号: 123456789

用户信息 / User Info
----------------------------------------
  昵称   (Nickname):  示例用户
  小红书号 (RedId):   123456789
  内部UID (UID):      5d1b3b6f000000000100053a
  注册时间 (Registration Time):
    UTC:      2019-07-02 11:09:35 UTC
    北京时间: 2019-07-02 19:09:35 CST
```

### 3. 自定义 Cookie 文件路径 / Custom cookie file path

```bash
python xhs_registration_time.py 123456789 --cookies /path/to/my_cookies.json
```

---

## 运行测试 / Run tests

```bash
python -m pytest tests.py -v
```

---

## 免责声明 / Disclaimer

本工具仅供学习和研究使用，请遵守小红书用户协议及相关法律法规。  
This tool is for educational and research purposes only. Please comply with Xiaohongshu's Terms of Service and applicable laws.
