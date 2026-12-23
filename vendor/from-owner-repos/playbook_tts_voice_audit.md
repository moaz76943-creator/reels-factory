# تدقيق صوت TTS
## متى تُستدعى
قبل أي عينة صوت أو ريلز بصوت.
## خطوات التنفيذ
حقوق 4 طبقات أو BLOCKED، grapheme مشكّل بلا espeak-ng، أرقام حروفًا، benchmark 45 جملة، DSP روبوتي، سماع مالك.
## الشواهد العدائية
F0 عالٍ/مسطح، كلمة محورية مشوهة، NOT_CLEARED قابل للنشر، تلقين ASR.
## أمر التحقق الآلي
python3 -m pytest tests/test_consultation_shared.py tests/test_consultation_670.py -q
