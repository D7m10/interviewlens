"""Definitions of the 15 clearly fictional, synthetic evaluation interviews (9 Arabic, 6 English).

Each case is written as a script of interviewer / candidate turns. The ground truth
(truth.json) is derived from the same script, so the labels are exactly what was
written on purpose:

    Q(qid, text)          the interviewer asks an entered question (qid) — text may be a paraphrase
    Q(None, text)         the interviewer asks an EXTRA question that is not in the company's list
    A(text, answered=..., points=[...], ...)
                          the candidate's answer to the previous question
        answered          yes / partial / no
        points            one label per expected point of that question: yes / partial / no
        off_topic         True when the answer moves away from the question
        has_example       True / False (None = not applicable / ambiguous)
        changes           intentional behavioral changes in this answer:
                          long_silence (>= 3 s before replying), fillers, fast_speech, very_short, very_long
        silence           seconds of silence before the answer (default: a normal 0.6-1.0 s)
        rate              TTS speaking rate (1.0 normal)

All names, companies and stories are invented. No real person is represented.
"""
from __future__ import annotations


def Q(qid, text, gap=None):
    return {"speaker": "interviewer", "asks": qid, "text": text, "gap": gap}


def A(text, answered="yes", points=None, off_topic=False, has_example=None, changes=None, silence=None, rate=1.0):
    return {"speaker": "candidate", "text": text, "answered": answered, "points": points or [],
            "off_topic": off_topic, "has_example": has_example, "changes": changes or [],
            "silence": silence, "rate": rate}


def q(qid, text, qtype, points):
    return {"id": qid, "text": text, "type": qtype, "expected_points": points}


CASES: list[dict] = []

# ------------------------------------------------------------------ Arabic (9)

CASES.append({
    "id": "c01_ar_strong", "lang": "ar", "format": "mp4",
    "description": "Arabic, strong complete answers (all expected points covered).",
    "job_title": "أخصائي خدمة عملاء",
    "criteria": "تواصل واضح، وتحمّل مسؤولية مشكلة العميل حتى حلّها.",
    "questions": [
        q("q1", "عرّفنا بنفسك وبخبرتك في خدمة العملاء.", "personal",
          ["يذكر خبرة سابقة في التعامل مع العملاء", "يذكر مهارات التواصل"]),
        q("q2", "حدثنا عن موقف تعاملت فيه مع عميل غاضب.", "behavioral",
          ["يصف موقفًا محددًا", "يوضح ما قام به", "يذكر النتيجة"]),
        q("q3", "كيف ترتب أولوياتك عندما ينتظر عدد كبير من العملاء؟", "behavioral",
          ["يشرح طريقة لترتيب الأولويات", "يذكر إبلاغ العملاء بوقت الانتظار"]),
        q("q4", "ما الأنظمة أو البرامج التي استخدمتها في دعم العملاء؟", "technical",
          ["يذكر أنظمة محددة مثل نظام تذاكر أو نظام إدارة علاقات العملاء", "يشرح كيف استخدمها"]),
        q("q5", "لماذا تريد العمل في خدمة العملاء معنا؟", "personal",
          ["يربط دوافعه بطبيعة الوظيفة", "يذكر شيئًا محددًا عن الشركة"]),
    ],
    "turns": [
        Q("q1", "أهلًا بك. عرّفنا بنفسك وبخبرتك في خدمة العملاء."),
        A("عملت ثلاث سنوات في مركز اتصال لشركة اتصالات، أرد على استفسارات الفواتير والباقات. وقبل ذلك عملت في متجر "
          "إلكترونيات أساعد الزبائن في اختيار الأجهزة. أحب أن أشرح المعلومة بوضوح وبهدوء، وأتأكد أن العميل فهم الحل قبل إنهاء المكالمة.",
          points=["yes", "yes"]),
        Q("q2", "حدثنا عن موقف تعاملت فيه مع عميل غاضب."),
        A("في إحدى المرات اتصل عميل غاضب لأن فاتورته تضاعفت فجأة. استمعت له حتى أنهى كلامه، ثم اعتذرت عن الإزعاج وراجعت "
          "الفاتورة معه سطرًا سطرًا. اكتشفت أن باقة إضافية فُعّلت بالخطأ، فألغيتها وأعدت المبلغ إلى حسابه. وفي النهاية شكرني العميل وبقي مشتركًا معنا.",
          points=["yes", "yes", "yes"], has_example=True),
        Q("q3", "كيف ترتب أولوياتك عندما ينتظر عدد كبير من العملاء؟"),
        A("أبدأ بالحالات التي توقفت فيها الخدمة تمامًا عن العميل، لأنها الأكثر ضررًا. بعدها أجيب عن الأسئلة السريعة حتى "
          "يتحرك الطابور. وأخبر العملاء المنتظرين بالوقت المتوقع للرد عليهم.",
          points=["yes", "yes"]),
        Q("q4", "ما الأنظمة أو البرامج التي استخدمتها في دعم العملاء؟"),
        A("استخدمت نظام زندسك لإدارة التذاكر، ونظام سيلزفورس لإدارة علاقات العملاء. كنت أصنّف كل تذكرة حسب نوع المشكلة، "
          "وأستخدم ردودًا جاهزة للأسئلة المتكررة، وهذا قلّل وقت الرد عندي بشكل واضح.",
          points=["yes", "yes"]),
        Q("q5", "لماذا تريد العمل في خدمة العملاء معنا؟"),
        A("أحب حل مشاكل الناس ورؤية المشكلة وقد أُغلقت. وقرأت أن فريقكم يخدم العملاء باللغتين العربية والإنجليزية، وأنا أتحدث اللغتين بطلاقة.",
          points=["yes", "yes"]),
    ],
})

CASES.append({
    "id": "c02_ar_offtopic", "lang": "ar", "format": "mp4",
    "description": "Arabic, one completely off-topic answer (question 3).",
    "job_title": "مندوب مبيعات",
    "criteria": "القدرة على الإقناع ومتابعة العملاء حتى إغلاق الصفقة.",
    "questions": [
        q("q1", "عرّفنا بنفسك وبخبرتك في المبيعات.", "personal",
          ["يذكر خبرة سابقة في المبيعات", "يذكر نتيجة أو إنجازًا رقميًا"]),
        q("q2", "كيف تتعامل مع عميل يقول إن السعر مرتفع؟", "behavioral",
          ["يسأل عن احتياج العميل أو يفهم اعتراضه", "يوضح القيمة مقابل السعر"]),
        q("q3", "حدثنا عن صفقة صعبة أغلقتها وكيف أغلقتها.", "behavioral",
          ["يصف صفقة محددة", "يشرح الخطوات التي قام بها", "يذكر النتيجة"]),
        q("q4", "كيف تنظم متابعة العملاء المحتملين؟", "technical",
          ["يذكر أداة أو طريقة للمتابعة", "يذكر جدولًا زمنيًا للمتابعة"]),
        q("q5", "ما هدفك المهني في السنوات الثلاث القادمة؟", "personal",
          ["يذكر هدفًا مهنيًا واضحًا", "يربطه بالمبيعات أو بالشركة"]),
    ],
    "turns": [
        Q("q1", "عرّفنا بنفسك وبخبرتك في المبيعات."),
        A("عملت سنتين مندوبة مبيعات في شركة مستلزمات مكتبية، وكنت مسؤولة عن عملاء منطقة الرياض. وفي السنة الثانية حققت مئة وعشرين بالمئة من الهدف السنوي.",
          points=["yes", "yes"]),
        Q("q2", "كيف تتعامل مع عميل يقول إن السعر مرتفع؟"),
        A("أسأل العميل أولًا بماذا يقارن السعر، وما الذي يحتاجه فعلًا. بعدها أوضح له ما يحصل عليه مقابل السعر، مثل الضمان "
          "والتوصيل السريع والدعم بعد البيع. وأحيانًا أقترح باقة أصغر تناسب ميزانيته.",
          points=["yes", "yes"]),
        Q("q3", "حدثنا عن صفقة صعبة أغلقتها وكيف أغلقتها."),
        A("أنا في الحقيقة أحب السفر كثيرًا، وزرت أكثر من عشر دول في السنوات الماضية. أكثر مكان أعجبني كان اليابان بسبب "
          "النظام والنظافة والأكل. وأخطط أن أزور أمريكا الجنوبية في السنة القادمة، وأحب أيضًا التصوير في رحلاتي.",
          answered="no", off_topic=True, points=["no", "no", "no"], has_example=False),
        Q("q4", "كيف تنظم متابعة العملاء المحتملين؟"),
        A("أسجل كل عميل محتمل في نظام إدارة العملاء، مع تاريخ آخر تواصل والخطوة التالية. وأتابع كل عميل خلال ثلاثة أيام من أول اجتماع، ثم مرة كل أسبوعين حتى يقرر.",
          points=["yes", "yes"]),
        Q("q5", "ما هدفك المهني في السنوات الثلاث القادمة؟"),
        A("هدفي أن أصبح مشرفة مبيعات لفريق صغير خلال ثلاث سنوات، وأن أساعد الفريق في الوصول إلى أهدافه هنا في الشركة.",
          points=["yes", "yes"]),
    ],
})

CASES.append({
    "id": "c03_ar_missing_points", "lang": "ar", "format": "mp4",
    "description": "Arabic, a general answer without a specific example (q2) and one expected point never mentioned (q4).",
    "job_title": "محاسب",
    "criteria": "الدقة في القيود والتقارير، والالتزام بمواعيد الإقفال.",
    "questions": [
        q("q1", "عرّفنا بنفسك وبخبرتك في المحاسبة.", "personal",
          ["يذكر خبرة في المحاسبة", "يذكر برنامجًا محاسبيًا استخدمه"]),
        q("q2", "حدثنا عن مرة اكتشفت فيها خطأً في الحسابات، وماذا فعلت؟", "behavioral",
          ["يصف موقفًا محددًا", "يوضح الخطوات التي اتخذها", "يذكر النتيجة"]),
        q("q3", "كيف تنظم عملك في فترة الإقفال الشهري؟", "technical",
          ["يذكر خطة أو قائمة مهام", "يذكر مواعيد أو أولويات"]),
        q("q4", "ما خبرتك في إعداد التقارير المالية؟", "technical",
          ["يذكر أنواع التقارير التي أعدها", "يذكر استخدام إكسل أو أدوات تحليل", "يذكر عرض التقارير على الإدارة"]),
        q("q5", "لماذا تريد الانتقال إلى شركتنا؟", "personal",
          ["يذكر سببًا مهنيًا", "يذكر شيئًا محددًا عن الشركة"]),
    ],
    "turns": [
        Q("q1", "عرّفنا بنفسك وبخبرتك في المحاسبة."),
        A("تخرجت من قسم المحاسبة قبل أربع سنوات، وعملت منذ ذلك الوقت في شركة توزيع أغذية. أتولى إعداد القيود اليومية والتسويات البنكية، وأستخدم برنامج أودو المحاسبي بشكل يومي.",
          points=["yes", "yes"]),
        Q("q2", "حدثنا عن مرة اكتشفت فيها خطأً في الحسابات، وماذا فعلت؟"),
        A("الأخطاء في الحسابات أمر طبيعي في أي شركة، والمهم هو الانتباه والدقة. المحاسب يجب أن يراجع عمله دائمًا، وأن يكون منظمًا في ملفاته. وأنا أحب الدقة في العمل بشكل عام.",
          answered="partial", points=["no", "no", "no"], has_example=False),
        Q("q3", "كيف تنظم عملك في فترة الإقفال الشهري؟"),
        A("أجهز قائمة مهام قبل نهاية الشهر بأسبوع، فيها التسويات والمستحقات والمصروفات. وأبدأ بالبنود التي تحتاج موافقات من أقسام أخرى لأنها تأخذ وقتًا أطول، وأحدد لكل بند موعدًا نهائيًا.",
          points=["yes", "yes"]),
        Q("q4", "ما خبرتك في إعداد التقارير المالية؟"),
        A("أعد كل شهر قائمة الدخل والميزانية العمومية وتقرير التدفقات النقدية. وأستخدم إكسل كثيرًا في تجهيز الجداول والرسوم البيانية.",
          points=["yes", "yes", "no"]),
        Q("q5", "لماذا تريد الانتقال إلى شركتنا؟"),
        A("أريد خبرة في شركة أكبر وفي قطاع مختلف. وأعرف أن شركتكم تعمل في عدة دول، وهذا سيعطيني خبرة في المحاسبة بعملات متعددة.",
          points=["yes", "yes"]),
    ],
})

CASES.append({
    "id": "c04_ar_short_long", "lang": "ar", "format": "mp4",
    "description": "Arabic, one very short answer (q2) and one very long answer (q3).",
    "job_title": "منسق موارد بشرية",
    "criteria": "التنظيم، والمحافظة على سرية بيانات الموظفين.",
    "questions": [
        q("q1", "عرّفنا بنفسك وبخبرتك في الموارد البشرية.", "personal",
          ["يذكر خبرة في الموارد البشرية", "يذكر مهام محددة قام بها"]),
        q("q2", "كيف تتعامل مع موظف جديد في أسبوعه الأول؟", "behavioral",
          ["يذكر برنامجًا تعريفيًا", "يذكر تعريفه بالفريق", "يذكر المتابعة معه"]),
        q("q3", "حدثنا عن مشروع في الموارد البشرية كنت مسؤولًا عنه.", "behavioral",
          ["يصف مشروعًا محددًا", "يوضح دوره في المشروع", "يذكر النتيجة"]),
        q("q4", "كيف تحافظ على سرية بيانات الموظفين؟", "technical",
          ["يذكر تقييد الوصول إلى الملفات", "يذكر عدم مشاركة البيانات إلا لمن يحتاجها"]),
        q("q5", "ما الذي تتطلع إليه في هذه الوظيفة؟", "personal",
          ["يذكر شيئًا يريد تعلمه أو تطويره", "يربطه بمهام الوظيفة"]),
    ],
    "turns": [
        Q("q1", "عرّفنا بنفسك وبخبرتك في الموارد البشرية."),
        A("عملت سنتين في قسم الموارد البشرية في مستشفى خاص. كنت أنسق المقابلات، وأجهز عقود الموظفين الجدد، وأتابع ملفات الإجازات.",
          points=["yes", "yes"]),
        Q("q2", "كيف تتعامل مع موظف جديد في أسبوعه الأول؟"),
        A("أرحب به وأعرّفه على الفريق.", answered="partial", points=["no", "yes", "no"], changes=["very_short"]),
        Q("q3", "حدثنا عن مشروع في الموارد البشرية كنت مسؤولًا عنه."),
        A("في السنة الماضية كُلّفت بمشروع لتحويل طلبات الإجازات من الورق إلى نظام إلكتروني. في البداية كانت الطلبات تُكتب "
          "على نماذج ورقية، وتنتقل بين المدير المباشر وقسم الموارد البشرية وقسم الرواتب، وكانت تضيع أحيانًا أو تتأخر أسبوعًا "
          "كاملًا. بدأت بجمع النماذج الحالية، وجلست مع ثلاثة مديرين ومع قسم الرواتب لأفهم الخطوات التي يمر بها كل طلب. بعد ذلك "
          "كتبت قائمة بالمتطلبات، مثل أن يرى الموظف رصيد إجازاته، وأن يصل الطلب إلى المدير برسالة، وأن ينتقل تلقائيًا إلى "
          "الرواتب بعد الموافقة. عملت مع فريق تقنية المعلومات على إعداد النموذج في النظام الموجود عندنا بدلًا من شراء برنامج "
          "جديد، وهذا وفّر على المستشفى تكلفة كبيرة. ثم جربنا النظام لمدة شهر في قسم واحد هو قسم الأشعة، وجمعت ملاحظات "
          "الموظفين وعدّلنا بعض الحقول التي كانت غير واضحة. بعد التجربة نشرنا النظام في كل الأقسام، وجهزت دليلًا مصورًا "
          "قصيرًا، وقدمت ثلاث ورش تدريبية للمشرفين. كنت أنا المسؤولة عن متابعة الخطة الزمنية وعن التواصل مع الأقسام وعن "
          "التدريب. وبعد ثلاثة أشهر من التشغيل، انخفض متوسط وقت الموافقة على الإجازة من ستة أيام إلى يوم واحد، وتوقفت "
          "الشكاوى من ضياع الطلبات تقريبًا، وأصبح قسم الرواتب يستلم البيانات جاهزة دون إدخال يدوي.",
          points=["yes", "yes", "yes"], has_example=True, changes=["very_long"]),
        Q("q4", "كيف تحافظ على سرية بيانات الموظفين؟"),
        A("أحفظ الملفات في نظام إلكتروني لا يدخله إلا موظفو القسم بكلمة مرور. ولا أرسل أي بيانات لموظف إلا إذا كان مديره المباشر أو قسم الرواتب ويحتاجها فعلًا لعمله.",
          points=["yes", "yes"]),
        Q("q5", "ما الذي تتطلع إليه في هذه الوظيفة؟"),
        A("أتطلع إلى أن أتعلم إدارة ملفات التوظيف بالكامل، من نشر الإعلان حتى توقيع العقد، لأن هذا جزء أساسي من الوظيفة عندكم.",
          points=["yes", "yes"]),
    ],
})

CASES.append({
    "id": "c05_ar_not_asked_extra", "lang": "ar", "format": "mp4",
    "description": "Arabic, entered question q4 is never asked; an extra unlisted question is asked after q2.",
    "job_title": "مساعد إداري",
    "criteria": "التنظيم وإدارة الوقت والتعامل المهني.",
    "questions": [
        q("q1", "عرّفنا بنفسك وبخبرتك الإدارية.", "personal",
          ["يذكر خبرة إدارية سابقة", "يذكر مهام مكتبية محددة"]),
        q("q2", "كيف تنظم جدول مواعيد مدير مشغول؟", "technical",
          ["يذكر استخدام تقويم إلكتروني", "يذكر ترك وقت بين المواعيد أو ترتيب الأولويات"]),
        q("q3", "ما البرامج المكتبية التي تتقنها؟", "technical",
          ["يذكر برامج محددة", "يذكر مثالًا على الاستخدام"]),
        q("q4", "كيف تتعامل مع المعلومات السرية في المكتب؟", "behavioral",
          ["يذكر عدم مشاركتها", "يذكر حفظها بشكل آمن"]),
        q("q5", "لماذا تركت عملك السابق؟", "personal",
          ["يذكر سببًا واضحًا", "يتحدث بشكل مهني عن عمله السابق"]),
    ],
    "turns": [
        Q("q1", "عرّفنا بنفسك وبخبرتك الإدارية."),
        A("عملت ثلاث سنوات سكرتيرة في مكتب محاماة. كنت أنظم مواعيد المحامين، وأرد على الهاتف، وأرتب الملفات الورقية والإلكترونية.",
          points=["yes", "yes"]),
        Q("q2", "كيف تنظم جدول مواعيد مدير مشغول؟"),
        A("أستخدم تقويم أوتلوك وأشاركه مع المدير. وأترك ربع ساعة بين كل اجتماعين، وأضع الاجتماعات المهمة في الصباح لأن جدوله يزدحم بعد الظهر.",
          points=["yes", "yes"]),
        Q(None, "هل تستطيع العمل بدوام مسائي عند الحاجة؟"),
        A("نعم، أستطيع العمل مساءً مرتين في الأسبوع دون مشكلة."),
        Q("q3", "ما البرامج المكتبية التي تتقنها؟"),
        A("أتقن وورد وإكسل وباوربوينت. وفي إكسل أعمل جداول متابعة للمصروفات مع معادلات وتنسيق شرطي.",
          points=["yes", "yes"]),
        Q("q5", "لماذا تركت عملك السابق؟"),
        A("المكتب انتقل إلى مدينة أخرى، وأنا أفضل البقاء هنا قرب عائلتي. وكانت تجربة جيدة تعلمت فيها الكثير عن التنظيم.",
          points=["yes", "yes"]),
    ],
})

CASES.append({
    "id": "c06_ar_reordered_paraphrased", "lang": "ar", "format": "mp4",
    "description": "Arabic, questions asked in a different order (q1, q3, q2, q5, q4) and in paraphrased wording.",
    "job_title": "فني دعم تقني",
    "criteria": "حل المشكلات التقنية وشرح الحلول للمستخدمين بوضوح.",
    "questions": [
        q("q1", "عرّفنا بنفسك وبخبرتك في الدعم التقني.", "personal",
          ["يذكر خبرة في الدعم التقني", "يذكر أنواع المشاكل التي حلها"]),
        q("q2", "كيف تشرح حلًا تقنيًا لمستخدم غير تقني؟", "behavioral",
          ["يذكر تبسيط اللغة وتجنب المصطلحات", "يذكر التأكد من فهم المستخدم"]),
        q("q3", "حدثنا عن مشكلة تقنية صعبة حللتها.", "technical",
          ["يصف مشكلة محددة", "يشرح خطوات الحل", "يذكر النتيجة"]),
        q("q4", "كيف توثق المشاكل والحلول؟", "technical",
          ["يذكر نظام تذاكر أو قاعدة معرفة", "يذكر كتابة الخطوات للرجوع إليها"]),
        q("q5", "ما الشهادات التقنية التي حصلت عليها أو تخطط لها؟", "personal",
          ["يذكر شهادة محددة", "يذكر خطة للتطوير"]),
    ],
    "turns": [
        Q("q1", "في البداية، حدثنا عن نفسك وعن خبرتك في مجال الدعم الفني."),
        A("عملت سنتين في قسم تقنية المعلومات في جامعة. كنت أحل مشاكل الطابعات والشبكة وكلمات المرور للموظفين، وأجهز أجهزة الموظفين الجدد.",
          points=["yes", "yes"]),
        Q("q3", "اذكر لنا مشكلة تقنية معقدة واجهتك، وكيف حللتها."),
        A("مرة انقطعت الشبكة عن مبنى كامل في وقت الاختبارات. فحصت المحول الرئيسي ووجدت أن منفذًا تالفًا يسبب حلقة في "
          "الشبكة، ففصلته ونقلت الأجهزة إلى منفذ آخر. وعادت الشبكة خلال عشرين دقيقة واكتملت الاختبارات في وقتها.",
          points=["yes", "yes", "yes"], has_example=True),
        Q("q2", "لو كان المستخدم لا يفهم المصطلحات التقنية، كيف توصل له الحل؟"),
        A("أتجنب المصطلحات وأستخدم أمثلة من الحياة اليومية، وأشرح خطوة واحدة في كل مرة. وفي النهاية أطلب منه أن يجرب الخطوات بنفسه أمامي حتى أتأكد أنه فهم.",
          points=["yes", "yes"]),
        Q("q5", "هل لديك شهادات مهنية في التقنية، أو تنوي الحصول على شهادة؟"),
        A("حصلت على شهادة كومبتيا إيه بلس، وأدرس الآن للحصول على شهادة سيسكو للشبكات خلال هذا العام.",
          points=["yes", "yes"]),
        Q("q4", "وأخيرًا، ما طريقتك في تسجيل الأعطال وحلولها؟"),
        A("أسجل كل عطل في نظام التذاكر مع وصف المشكلة والحل. وإذا تكررت المشكلة أكتب مقالًا قصيرًا في قاعدة المعرفة بالخطوات حتى يستفيد منه الزملاء.",
          points=["yes", "yes"]),
    ],
})

CASES.append({
    "id": "c07_ar_silence_fillers", "lang": "ar", "format": "mp4",
    "description": "Arabic, an intentional 3.5 s silence before answer 3 plus many filler words in that answer.",
    "job_title": "منسق تسويق",
    "criteria": "تنظيم الحملات وقياس نتائجها.",
    "questions": [
        q("q1", "عرّفنا بنفسك وبخبرتك في التسويق.", "personal",
          ["يذكر خبرة في التسويق", "يذكر قنوات تسويقية عمل عليها"]),
        q("q2", "كيف تقيس نجاح حملة تسويقية؟", "technical",
          ["يذكر مؤشرات قياس مثل النقرات أو المبيعات", "يذكر مقارنة النتائج بالهدف"]),
        q("q3", "حدثنا عن حملة لم تحقق النتائج المتوقعة، وماذا تعلمت منها.", "behavioral",
          ["يصف حملة محددة", "يذكر ما تعلمه"]),
        q("q4", "كيف تتعاون مع فريق التصميم؟", "behavioral",
          ["يذكر إرسال متطلبات واضحة", "يذكر مواعيد أو مراجعات"]),
        q("q5", "لماذا اخترت التسويق مجالًا مهنيًا؟", "personal",
          ["يذكر سببًا مهنيًا واضحًا", "يربطه بمهارة لديه"]),
    ],
    "turns": [
        Q("q1", "عرّفنا بنفسك وبخبرتك في التسويق."),
        A("عملت سنة ونصفًا في وكالة إعلانية صغيرة. كنت أنسق حملات على إنستغرام وسناب شات، وأتابع مع المصممين مواعيد تسليم الإعلانات.",
          points=["yes", "yes"]),
        Q("q2", "كيف تقيس نجاح حملة تسويقية؟"),
        A("أحدد الهدف قبل الحملة، مثل عدد الزيارات أو عدد الطلبات. وبعد الحملة أقارن النتائج بالهدف، وأنظر إلى نسبة النقر وتكلفة كل طلب.",
          points=["yes", "yes"]),
        Q("q3", "حدثنا عن حملة لم تحقق النتائج المتوقعة، وماذا تعلمت منها."),
        A("يعني... اممم... كانت هناك حملة، يعني، لمطعم جديد، اممم، والنتائج كانت، يعني، أقل من المتوقع. اممم، تعلمت، "
          "يعني، أن أختبر الإعلان على جمهور صغير أولًا، يعني، قبل أن نصرف الميزانية كاملة.",
          points=["yes", "yes"], has_example=True, changes=["long_silence", "fillers"], silence=3.5),
        Q("q4", "كيف تتعاون مع فريق التصميم؟"),
        A("أرسل للمصمم ملخصًا مكتوبًا فيه الهدف والجمهور والمقاسات المطلوبة. ونتفق على موعد للمسودة الأولى، ثم جولة مراجعة واحدة قبل النشر.",
          points=["yes", "yes"]),
        Q("q5", "لماذا اخترت التسويق مجالًا مهنيًا؟"),
        A("لأني أحب فهم سلوك الجمهور وتحويل الأرقام إلى قرارات. ولدي مهارة في الكتابة، وهذا يساعدني في صياغة الرسائل الإعلانية.",
          points=["yes", "yes"]),
    ],
})

CASES.append({
    "id": "c08_ar_noisy", "lang": "ar", "format": "mp4", "noise_snr_db": 8,
    "description": "Arabic, complete answers but strong background noise (SNR about 8 dB).",
    "job_title": "موظف استقبال فندق",
    "criteria": "خدمة الضيوف بسرعة ولباقة.",
    "questions": [
        q("q1", "عرّفنا بنفسك وبخبرتك في الضيافة.", "personal",
          ["يذكر خبرة في الفنادق أو الضيافة", "يذكر مهام الاستقبال"]),
        q("q2", "ماذا تفعل إذا وصل ضيف ولم تجد حجزه في النظام؟", "behavioral",
          ["يذكر التحقق من بيانات الحجز", "يذكر تقديم حل بديل للضيف"]),
        q("q3", "حدثنا عن موقف ساعدت فيه ضيفًا في طلب غير معتاد.", "behavioral",
          ["يصف موقفًا محددًا", "يذكر النتيجة"]),
        q("q4", "كيف تتعامل مع طابور طويل عند تسجيل الدخول؟", "behavioral",
          ["يذكر طلب المساعدة من زميل", "يذكر تجهيز البطاقات مسبقًا أو تسريع الإجراءات"]),
        q("q5", "ما اللغات التي تتحدثها؟", "personal",
          ["يذكر اللغات", "يذكر مستوى الإتقان"]),
    ],
    "turns": [
        Q("q1", "عرّفنا بنفسك وبخبرتك في الضيافة."),
        A("عملت سنتين في استقبال فندق في جدة. كنت أسجل دخول الضيوف وخروجهم، وأرد على طلباتهم عبر الهاتف.",
          points=["yes", "yes"]),
        Q("q2", "ماذا تفعل إذا وصل ضيف ولم تجد حجزه في النظام؟"),
        A("أطلب منه رقم التأكيد وأبحث بالاسم والتاريخ ورقم الهاتف. وإذا لم أجد الحجز أعرض عليه غرفة متاحة بنفس السعر، ثم أتابع مع قسم الحجوزات لمعرفة السبب.",
          points=["yes", "yes"]),
        Q("q3", "حدثنا عن موقف ساعدت فيه ضيفًا في طلب غير معتاد."),
        A("مرة طلب ضيف كعكة عيد ميلاد لزوجته في منتصف الليل. اتصلت بمخبز يعمل على مدار الساعة ورتبت التوصيل إلى الغرفة. وفي الصباح ترك الضيف رسالة شكر للإدارة.",
          points=["yes", "yes"], has_example=True),
        Q("q4", "كيف تتعامل مع طابور طويل عند تسجيل الدخول؟"),
        A("أطلب من زميل فتح جهاز ثانٍ، وأجهز بطاقات الغرف للحجوزات المؤكدة مسبقًا حتى يكون التسجيل أسرع.",
          points=["yes", "yes"]),
        Q("q5", "ما اللغات التي تتحدثها؟"),
        A("أتحدث العربية والإنجليزية بطلاقة، ولدي مستوى متوسط في الفرنسية.", points=["yes", "yes"]),
    ],
})

CASES.append({
    "id": "c09_ar_audio_only", "lang": "ar", "format": "wav",
    "description": "Arabic, audio-only recording (WAV, no video track).",
    "job_title": "مدرب تدريب مهني",
    "criteria": "تصميم التدريب وقياس أثره.",
    "questions": [
        q("q1", "عرّفنا بنفسك وبخبرتك في التدريب.", "personal",
          ["يذكر خبرة تدريبية", "يذكر نوع الفئة التي دربها"]),
        q("q2", "كيف تتأكد أن المتدربين استفادوا من الدورة؟", "technical",
          ["يذكر اختبارًا أو تقييمًا", "يذكر متابعة بعد الدورة"]),
        q("q3", "حدثنا عن متدرب كان يواجه صعوبة، وكيف ساعدته.", "behavioral",
          ["يصف موقفًا محددًا", "يوضح ما فعله", "يذكر النتيجة"]),
        q("q4", "ما الأدوات التي تستخدمها في التدريب عن بعد؟", "technical",
          ["يذكر أدوات محددة", "يذكر طريقة لزيادة التفاعل"]),
    ],
    "turns": [
        Q("q1", "عرّفنا بنفسك وبخبرتك في التدريب."),
        A("أعمل مدربة منذ خمس سنوات في معهد للتدريب المهني، وأدرب الموظفين الجدد في قطاع البنوك على مهارات خدمة العملاء.",
          points=["yes", "yes"]),
        Q("q2", "كيف تتأكد أن المتدربين استفادوا من الدورة؟"),
        A("أعمل اختبارًا قصيرًا في بداية الدورة ونهايتها وأقارن النتيجتين. وبعد شهر أرسل استبيانًا للمتدربين ومديريهم لمعرفة ما طبقوه فعلًا.",
          points=["yes", "yes"]),
        Q("q3", "حدثنا عن متدرب كان يواجه صعوبة، وكيف ساعدته."),
        A("كان عندي متدرب يتردد في المشاركة أمام المجموعة. أعطيته دورًا صغيرًا في تمرين ثنائي أولًا، ثم زدت دوره تدريجيًا. وفي آخر يوم قدّم عرضًا كاملًا أمام المجموعة.",
          points=["yes", "yes", "yes"], has_example=True),
        Q("q4", "ما الأدوات التي تستخدمها في التدريب عن بعد؟"),
        A("أستخدم زووم ومايكروسوفت تيمز، ومعها أداة للأسئلة السريعة والتصويت، حتى يبقى المتدربون مشاركين طوال الوقت.",
          points=["yes", "yes"]),
    ],
})

# ------------------------------------------------------------------ English (6)

CASES.append({
    "id": "c10_en_strong", "lang": "en", "format": "mp4",
    "description": "English, strong complete answers.",
    "job_title": "Data Analyst",
    "criteria": "Accurate analysis and clear communication of results.",
    "questions": [
        q("q1", "Can you introduce yourself and your experience with data analysis?", "personal",
          ["Mentions relevant analysis experience", "Names tools they use"]),
        q("q2", "Tell us about a time your analysis changed a business decision.", "behavioral",
          ["Describes a specific situation", "Explains the analysis they did", "States the result"]),
        q("q3", "How do you check that your data is correct before you share a report?", "technical",
          ["Mentions validation checks", "Mentions comparing with a trusted source"]),
        q("q4", "How do you explain a complex result to people who are not technical?", "behavioral",
          ["Mentions simple visuals or plain language", "Mentions focusing on the decision or action"]),
        q("q5", "Why are you interested in this position?", "personal",
          ["Connects motivation to the role", "Mentions something specific about the company"]),
    ],
    "turns": [
        Q("q1", "Welcome. Can you introduce yourself and your experience with data analysis?"),
        A("I have worked for three years as a data analyst at a retail chain. I build weekly sales reports in SQL and Power BI, and I clean data in Python.",
          points=["yes", "yes"]),
        Q("q2", "Tell us about a time your analysis changed a business decision."),
        A("Last year our team planned to close two stores with low sales. I compared sales per square meter and found that both "
          "stores were actually profitable once rent was included. As a result, management kept one store open and renegotiated the rent for the other.",
          points=["yes", "yes", "yes"], has_example=True),
        Q("q3", "How do you check that your data is correct before you share a report?"),
        A("I check row counts and missing values after every load, and I look for duplicates. Then I compare the totals with the finance system, which is our trusted source.",
          points=["yes", "yes"]),
        Q("q4", "How do you explain a complex result to people who are not technical?"),
        A("I use one simple chart and plain words. I start with the decision they need to make, and then I show only the numbers that support it.",
          points=["yes", "yes"]),
        Q("q5", "Why are you interested in this position?"),
        A("I want to work on bigger datasets and more advanced forecasting. I also saw that your company is building a new data platform, and I would like to help with that.",
          points=["yes", "yes"]),
    ],
})

CASES.append({
    "id": "c11_en_paraphrase_noexample", "lang": "en", "format": "mp4",
    "description": "English, expected points covered in paraphrased words (q2, q4) and a general answer with no example (q3).",
    "job_title": "Project Coordinator",
    "criteria": "Keeps plans up to date and informs people early.",
    "questions": [
        q("q1", "Please introduce yourself and your project experience.", "personal",
          ["Mentions project coordination experience", "Mentions the size or type of projects"]),
        q("q2", "How do you keep stakeholders up to date?", "behavioral",
          ["Mentions regular status updates", "Mentions a shared tracking tool"]),
        q("q3", "Tell us about a time a project was delayed and what you did.", "behavioral",
          ["Describes a specific situation", "Explains the actions taken", "States the result"]),
        q("q4", "How do you handle several deadlines at the same time?", "behavioral",
          ["Mentions prioritizing by urgency or impact", "Mentions breaking work into smaller tasks"]),
        q("q5", "Which project management tools do you use?", "technical",
          ["Names specific tools", "Explains how they use them"]),
    ],
    "turns": [
        Q("q1", "Please introduce yourself and your project experience."),
        A("I have been a project coordinator for two years at a construction company. I support three site managers on residential projects of around fifty apartments each.",
          points=["yes", "yes"]),
        Q("q2", "How do you keep stakeholders up to date?"),
        A("Every Monday I send a short email with what was done, what is next, and any risks. Everybody can also open our shared board in Trello, so nobody has to ask me where things stand.",
          points=["yes", "yes"]),
        Q("q3", "Tell us about a time a project was delayed and what you did."),
        A("Delays happen in every project, so I think communication is the most important thing. A coordinator should always keep the plan updated and tell people early. I always try to stay organized.",
          answered="partial", points=["no", "no", "no"], has_example=False),
        Q("q4", "How do you handle several deadlines at the same time?"),
        A("I look at which deadline affects the most people if it slips, and I start there. Big deliverables I split into small pieces with their own dates, so I can see early if something is late.",
          points=["yes", "yes"]),
        Q("q5", "Which project management tools do you use?"),
        A("Mostly Trello and Microsoft Project. I use Project for the master schedule and Trello for daily tasks with the site teams.",
          points=["yes", "yes"]),
    ],
})

CASES.append({
    "id": "c12_en_not_asked_extra", "lang": "en", "format": "mp4",
    "description": "English, entered question q3 is never asked; an extra unlisted question is asked after q4.",
    "job_title": "Retail Store Supervisor",
    "criteria": "Team leadership and customer experience.",
    "questions": [
        q("q1", "Can you introduce yourself and your retail experience?", "personal",
          ["Mentions retail experience", "Mentions supervising or training others"]),
        q("q2", "How do you motivate your team on a busy day?", "behavioral",
          ["Mentions clear task assignment", "Mentions recognition or support"]),
        q("q3", "How do you reduce stock losses in a store?", "technical",
          ["Mentions regular stock counts", "Mentions staff awareness"]),
        q("q4", "Tell us about a time you handled a conflict between two employees.", "behavioral",
          ["Describes a specific situation", "Explains what they did", "States the result"]),
        q("q5", "What would you improve in a store's customer experience?", "other",
          ["Mentions a specific improvement", "Explains why it helps customers"]),
    ],
    "turns": [
        Q("q1", "Can you introduce yourself and your retail experience?"),
        A("I have worked in retail for four years, first as a cashier and then as a shift leader in a clothing store. As shift leader I train new staff and plan the breaks.",
          points=["yes", "yes"]),
        Q("q2", "How do you motivate your team on a busy day?"),
        A("Before we open, I give everyone a clear area and one goal for the day. During the day I help at the busiest counter myself, and I thank people by name in the evening meeting.",
          points=["yes", "yes"]),
        Q("q4", "Tell us about a time you handled a conflict between two employees."),
        A("Two cashiers argued about who should take the weekend shifts. I met them separately, then together, and we made a fair rotation for the next two months. After that there were no more complaints about weekends.",
          points=["yes", "yes", "yes"], has_example=True),
        Q(None, "Are you able to start next month?"),
        A("Yes, I can start on the first of next month."),
        Q("q5", "What would you improve in a store's customer experience?"),
        A("I would add a small express counter for customers with one or two items, because long queues are the main complaint in most stores.",
          points=["yes", "yes"]),
    ],
})

CASES.append({
    "id": "c13_en_silence_fillers_fast", "lang": "en", "format": "mp4",
    "description": "English, a 3.5 s silence plus many fillers before/in answer 2, and a clearly faster answer 4.",
    "job_title": "Call Center Agent",
    "criteria": "Solves the caller's issue and explains next steps.",
    "questions": [
        q("q1", "Can you tell us about yourself and your call center experience?", "personal",
          ["Mentions call center or phone support experience", "Mentions the type of calls handled"]),
        q("q2", "Tell us about a call you found difficult and how you handled it.", "behavioral",
          ["Describes a specific call", "Explains what they did"]),
        q("q3", "How do you meet call time targets without rushing customers?", "behavioral",
          ["Mentions efficient tools or scripts", "Mentions confirming the customer's issue is solved"]),
        q("q4", "What do you do when you do not know the answer to a question?", "behavioral",
          ["Mentions checking a resource or asking a colleague", "Mentions telling the customer what happens next"]),
        q("q5", "Why do you want to join our support team?", "personal",
          ["Connects motivation to the role", "Mentions something specific about the company"]),
    ],
    "turns": [
        Q("q1", "Can you tell us about yourself and your call center experience?"),
        A("I worked for one year in an inbound call center for an internet provider. I handled billing questions and basic connection problems.",
          points=["yes", "yes"]),
        Q("q2", "Tell us about a call you found difficult and how you handled it."),
        A("Umm, well, uh, there was, umm, a customer who, uh, called about, umm, a cancelled order. Uh, I, umm, checked the, uh, "
          "order history and, umm, I offered, uh, a new delivery date.",
          points=["yes", "yes"], has_example=True, changes=["long_silence", "fillers"], silence=3.5),
        Q("q3", "How do you meet call time targets without rushing customers?"),
        A("I keep the knowledge base open so I can find answers fast. Before I end the call, I ask if the problem is fully solved.",
          points=["yes", "yes"]),
        Q("q4", "What do you do when you do not know the answer to a question?"),
        A("I put the customer on a short hold and check the knowledge base or ask my team leader. Then I come back and explain exactly what will happen next and when they will hear from us.",
          points=["yes", "yes"], changes=["fast_speech"], rate=1.7),
        Q("q5", "Why do you want to join our support team?"),
        A("I enjoy solving problems on the phone, and I know your team supports customers in both English and Arabic, which fits my skills.",
          points=["yes", "yes"]),
    ],
})

CASES.append({
    "id": "c14_en_short_long_offtopic", "lang": "en", "format": "mp4",
    "description": "English, a very short answer (q2), an off-topic answer (q3) and a very long answer (q4).",
    "job_title": "Junior Accountant",
    "criteria": "Accuracy and meeting closing deadlines.",
    "questions": [
        q("q1", "Please introduce yourself and your accounting background.", "personal",
          ["Mentions accounting education or experience", "Mentions accounting software"]),
        q("q2", "How do you make sure your work has no errors?", "technical",
          ["Mentions reviewing or reconciling", "Mentions a checklist or second review"]),
        q("q3", "Tell us about a time you had to meet a tight deadline.", "behavioral",
          ["Describes a specific situation", "Explains how they organized the work", "States the result"]),
        q("q4", "What did you learn during your internship?", "personal",
          ["Mentions specific tasks or skills learned", "Mentions an example from the internship"]),
        q("q5", "Why do you want to work in our finance team?", "personal",
          ["Connects motivation to the role", "Mentions something specific about the company"]),
    ],
    "turns": [
        Q("q1", "Please introduce yourself and your accounting background."),
        A("I graduated in accounting last year and did a six month internship at an audit firm. I used QuickBooks and Excel every day.",
          points=["yes", "yes"]),
        Q("q2", "How do you make sure your work has no errors?"),
        A("I check it twice.", answered="partial", points=["partial", "no"], changes=["very_short"]),
        Q("q3", "Tell us about a time you had to meet a tight deadline."),
        A("My favorite hobby is football, and I play with friends every Friday evening. I also follow the European leagues and I "
          "support a team from Spain. Sometimes we travel to watch a match together, which is always a lot of fun.",
          answered="no", off_topic=True, points=["no", "no", "no"], has_example=False),
        Q("q4", "What did you learn during your internship?"),
        A("During my internship at the audit firm I learned a lot, both technical skills and how a professional team works. In "
          "the first month I mostly prepared bank reconciliations for small clients. I learned to match every transaction with "
          "the bank statement and to write a short note for each difference. After that, my supervisor asked me to help with the "
          "year end audit of a furniture company. I tested a sample of sixty purchase invoices, checking that each one had an "
          "approved purchase order and a delivery note. I found four invoices without a delivery note, and I learned how to "
          "document these findings in the working papers so the senior auditor could follow up with the client. I also learned "
          "to use Excel much better, for example pivot tables and lookup formulas, because we had to compare thousands of lines "
          "from the client's system. Another thing I learned was how to plan my day around deadlines, because the audit team "
          "had a fixed date to deliver the report. In the last two months I prepared draft notes for the financial statements, "
          "such as the fixed assets note and the receivables note, and my supervisor reviewed them with me line by line. "
          "Overall, the internship taught me how accounting standards are applied in real companies, not only in textbooks, "
          "and how important clear documentation is.",
          points=["yes", "yes"], has_example=True, changes=["very_long"]),
        Q("q5", "Why do you want to work in our finance team?"),
        A("I want to grow in a team where I can learn financial reporting. I read that your finance team closes the books in five days, and I want to learn how that works.",
          points=["yes", "yes"]),
    ],
})

CASES.append({
    "id": "c15_en_corrupted", "lang": "en", "format": "corrupt",
    "description": "English, the uploaded file is corrupted (random bytes with an .mp4 name). Expected: a clear error, no report.",
    "job_title": "Office Administrator",
    "criteria": "Organization and reliability.",
    "questions": [
        q("q1", "Can you introduce yourself and your office experience?", "personal",
          ["Mentions office or administrative experience", "Mentions specific tasks"]),
        q("q2", "How do you organize shared files for a team?", "technical",
          ["Mentions a folder structure or naming rule", "Mentions access rights"]),
        q("q3", "Tell us about a time you solved a scheduling problem.", "behavioral",
          ["Describes a specific situation", "States the result"]),
        q("q4", "Why do you want this job?", "personal",
          ["Connects motivation to the role", "Mentions something specific about the company"]),
    ],
    "turns": [],
})

assert len(CASES) == 15
assert sum(c["lang"] == "ar" for c in CASES) == 9
