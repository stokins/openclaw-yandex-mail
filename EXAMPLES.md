Yandex Mail Skill Examples

## 1. Search for unseen agency emails

```json
{
  "command": "search",
  "options": {
    "unseen": true,
    "subject": "agency"
  }
}
```

## 2. Read specific email

```json
{
  "command": "read",
  "options": {
    "uid": "123"
  }
}
```

## 3. Send your cleaned CSV list

```json
{
  "command": "send",
  "options": {
    "to": "partnerexample.com",
    "subject": "Agencies List",
    "text": "Here is the cleaned list.",
    "attach": "C:/Users/User/.openclaw/workspace/final_mailing_list.csv"
  }
}
```
