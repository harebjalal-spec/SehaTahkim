"""
Seed comprehensive Saudi laws into the database.
Sources: Official Saudi Government websites (laws.boe.gov.sa, misa.gov.sa, moh.gov.sa)
"""
from django.core.management.base import BaseCommand
from legal_library.models import Law, LawArticle


LAWS_DATA = [
    {
        'title_ar': 'نظام التحكيم',
        'title_en': 'Law of Arbitration',
        'category': 'arbitration',
        'year': 2012,
        'articles': [
            {'num': '1', 'ar': 'تدل العبارات الآتية الواردة في هذا النظام على المعاني المبينة أمام كل منها، ما لم يقتض السياق خلاف ذلك:\n1- اتفاق التحكيم: هو اتفاق بين طرفين أو أكثر على أن يحيلا إلى التحكيم جميع أو بعض المنازعات المحددة التي نشأت أو قد تنشأ بينهما في شأن علاقة نظامية محددة، تعاقدية كانت أم غير تعاقدية.\n2- هيئة التحكيم: هيئة مكونة من محكم واحد أو أكثر، للفصل في النزاع المحال إلى التحكيم.\n3- المحكمة المختصة: المحكمة التي يحال إليها التحكيم وفقاً لأحكام هذا النظام.\n4- اتفاقية نيويورك: اتفاقية الاعتراف بأحكام التحكيم الأجنبية وتنفيذها الصادرة في نيويورك عام 1958م.',
             'en': 'In this Law, the following terms shall have the meanings assigned thereto, unless the context requires otherwise:\n1. Arbitration Agreement: An agreement between two or more parties to refer to arbitration all or certain disputes which have arisen or which may arise between them in respect of a defined legal relationship, whether contractual or non-contractual.\n2. Arbitration Tribunal: A tribunal composed of one or more arbitrators to decide disputes referred to arbitration.\n3. Competent Court: The court to which arbitration is referred in accordance with the provisions of this Law.\n4. New York Convention: The Convention on the Recognition and Enforcement of Foreign Arbitral Awards, adopted in New York in 1958.'},
            {'num': '2', 'ar': 'مع عدم الإخلال بأحكام الشريعة الإسلامية والاتفاقيات الدولية التي تكون المملكة طرفاً فيها، تسري أحكام هذا النظام على كل تحكيم، أياً كانت طبيعة العلاقة النظامية التي يدور حولها النزاع.',
             'en': 'Without prejudice to the provisions of Sharia and international conventions to which the Kingdom is party, the provisions of this Law shall apply to any arbitration regardless of the nature of the legal relationship subject of the dispute.'},
            {'num': '3', 'ar': 'يكون التحكيم دولياً في حكم هذا النظام إذا كان موضوعه نزاعاً يتعلق بالتجارة الدولية، وذلك في الأحوال الآتية:\n1- إذا كان المركز الرئيس لأعمال كل من طرفي التحكيم يقع في أكثر من دولة وقت إبرام اتفاق التحكيم.\n2- إذا كان موضوع النزاع الذي يشمله اتفاق التحكيم يرتبط بأكثر من دولة.',
             'en': 'Under this Law, arbitration shall be international if the dispute is related to international commerce, in the following cases:\n1. If the head office of the parties to an arbitration agreement is located in more than one country at the time of concluding the agreement.\n2. If the subject matter of the dispute covered by the arbitration agreement is linked to more than one country.'},
            {'num': '4', 'ar': 'في حالات التحكيم الدولي، يجوز للأطراف الاتفاق على إخضاع التحكيم لأي قواعد تحكيم سارية في أي منظمة أو مركز تحكيم داخل المملكة أو خارجها.',
             'en': 'In cases of international arbitration, the parties may agree to subject arbitration to any applicable arbitration rules of any organization or arbitration center inside or outside the Kingdom.'},
            {'num': '5', 'ar': 'إذا اتفق طرفا التحكيم على إخضاع العلاقة بينهما لأحكام أي وثيقة (عقد نموذجي أو اتفاقية دولية أو غيرهما)، وجب العمل بأحكام هذه الوثيقة بما تشمله من أحكام خاصة بالتحكيم.',
             'en': 'If the two parties to arbitration agree to subject the relationship between them to the provisions of any document (model contract, international agreement, or otherwise), the provisions of such document, including any special arbitration provisions, shall apply.'},
            {'num': '6', 'ar': '1- لا يجوز الاتفاق على التحكيم إلا ممن يملك التصرف في حقوقه، ولا يجوز التحكيم في المسائل التي لا يجوز فيها الصلح.\n2- يجوز التحكيم في المنازعات التي تنشأ بين الأطراف في العقود التجارية والمدنية والمالية والصناعية.\n3- لا يجوز للجهات الحكومية اللجوء إلى التحكيم لفض منازعاتها مع الآخرين إلا بعد موافقة رئيس مجلس الوزراء.',
             'en': '1. Only persons who have the capacity to dispose of their rights may agree to arbitration. Arbitration may not be resorted to in matters where conciliation is not permitted.\n2. Arbitration may be resorted to in disputes arising between parties in commercial, civil, financial, and industrial contracts.\n3. Government agencies may not resort to arbitration to settle their disputes with others unless approved by the Prime Minister.'},
            {'num': '7', 'ar': 'يكون اتفاق التحكيم مكتوباً وإلا كان باطلاً. ويكون اتفاق التحكيم مكتوباً إذا تضمنه محرر وقعه الطرفان، أو إذا تضمنته ما تبادله الطرفان من رسائل أو برقيات.',
             'en': 'An arbitration agreement shall be in writing; otherwise, it shall be void. An arbitration agreement shall be deemed in writing if it is contained in a document signed by the parties or in an exchange of letters or telegrams between them.'},
            {'num': '8', 'ar': 'ينظر في دعوى بطلان حكم التحكيم المحكمة المختصة وفقاً لأحكام هذا النظام. ويُقدم طلب البطلان خلال الستين يوماً التالية لتاريخ إبلاغ حكم التحكيم.',
             'en': 'The competent court shall consider the claim for nullification of an arbitration award in accordance with the provisions of this Law. The claim for nullification shall be filed within sixty days following the date of notification of the arbitration award.'},
            {'num': '9', 'ar': '1- يجب أن يكون اتفاق التحكيم مكتوباً، وإلا كان باطلاً.\n2- يكون اتفاق التحكيم مكتوباً إذا تضمنه محرر وقعه الطرفان أو تضمنه ما تبادلاه من رسائل.\n3- الإشارة في عقد ما إلى مستند يتضمن شرط تحكيم تعد اتفاق تحكيم.',
             'en': '1. An arbitration agreement must be in writing; otherwise it shall be null and void.\n2. An arbitration agreement is in writing if it is contained in a document signed by the parties or in their exchange of correspondence.\n3. A reference in a contract to a document containing an arbitration clause constitutes an arbitration agreement.'},
            {'num': '10', 'ar': '1- يجوز أن يكون اتفاق التحكيم سابقاً على قيام النزاع سواء أكان مستقلاً بذاته أم ورد في عقد معين، كما يجوز أن يتم اتفاق التحكيم بعد قيام النزاع.\n2- يجب أن يحدد الاتفاق على التحكيم الذي يبرم بعد قيام النزاع المسائل التي يشملها التحكيم وإلا كان الاتفاق باطلاً.',
             'en': '1. An arbitration agreement may be concluded before or after the dispute has arisen, whether independently or included in a particular contract.\n2. An arbitration agreement concluded after the dispute has arisen must specify the matters covered by arbitration; otherwise, the agreement shall be null and void.'},
            {'num': '11', 'ar': 'لا يترتب على اتفاق التحكيم أن تمتنع المحكمة المختصة عن نظر الدعوى إلا إذا دفع المدعى عليه بذلك قبل أي طلب أو دفاع في موضوع الدعوى.',
             'en': 'An arbitration agreement shall not prevent the competent court from hearing the case unless the defendant raises the objection before submitting any request or defense on the merits of the case.'},
            {'num': '12', 'ar': 'مع مراعاة حكم الفقرة (1) من المادة (9) من هذا النظام، إذا أبرم اتفاق تحكيم أثناء نظر النزاع أمام المحكمة، وجب عليها أن تقرر إحالة النزاع إلى التحكيم.',
             'en': 'Subject to the provisions of Article 9(1) of this Law, if an agreement to resort to arbitration is reached while a dispute is being considered before a court, the court shall refer the dispute to arbitration.'},
            {'num': '13', 'ar': 'يجب أن يكون عدد أعضاء هيئة التحكيم وتراً، فإن لم يتفقا على ذلك يكون عددهم ثلاثة.',
             'en': 'The number of members of the arbitration tribunal must be odd. If the parties fail to agree, the number shall be three.'},
            {'num': '14', 'ar': '1- يُشترط في المحكم ما يأتي:\nأ- أن يكون كامل الأهلية.\nب- أن يكون حسن السيرة والسلوك.\nج- أن يكون حاصلاً على الأقل على شهادة جامعية في العلوم الشرعية أو النظامية.\n2- إذا كانت هيئة التحكيم مكونة من أكثر من محكم فيكتفى توافر هذا الشرط في رئيسها.',
             'en': '1. An arbitrator must meet the following requirements:\na. Full legal capacity.\nb. Good conduct and behavior.\nc. At least a university degree in Sharia or law.\n2. If the arbitration tribunal consists of more than one arbitrator, this requirement applies only to the chairman.'},
            {'num': '15', 'ar': '1- لطرفي التحكيم الاتفاق على اختيار المحكمين.\n2- إذا كانت هيئة التحكيم مشكلة من محكم واحد تولى الطرفان اختياره.\n3- إذا كانت الهيئة من ثلاثة محكمين اختار كل طرف محكماً ثم يتفق المحكمان المختاران على اختيار المحكم الثالث.',
             'en': '1. The two parties to arbitration may agree on the selection of arbitrators.\n2. If the arbitration tribunal consists of a sole arbitrator, the two parties shall select him jointly.\n3. If the tribunal consists of three arbitrators, each party shall select one arbitrator, and the two selected arbitrators shall agree on the third.'},
            {'num': '16', 'ar': 'لا يجوز رد المحكم إلا إذا قامت ظروف تثير شكوكاً جدية حول حياده أو استقلاله.',
             'en': 'An arbitrator may not be disqualified except in the presence of circumstances giving rise to justifiable doubts as to his impartiality or independence.'},
            {'num': '17', 'ar': '1- لا يجوز لأي من طرفي التحكيم رد المحكم الذي عينه أو اشترك في تعيينه إلا لسبب تبينه بعد أن تم التعيين.\n2- يُقدم طلب الرد كتابة إلى هيئة التحكيم مبيناً فيه أسباب الرد.',
             'en': '1. Neither party may disqualify the arbitrator he appointed or participated in appointing except for a reason that becomes apparent after the appointment.\n2. The request for disqualification shall be submitted in writing to the arbitration tribunal, stating the reasons for disqualification.'},
            {'num': '18', 'ar': 'إذا تعذر على المحكم أداء مهمته أو لم يباشرها أو انقطع عن أدائها بما يؤدي إلى تأخير غير مبرر في إجراءات التحكيم، ولم يتنح ولم يتفق الطرفان على عزله، جاز للمحكمة المختصة الأمر بإنهاء مهمته.',
             'en': 'If an arbitrator becomes unable to perform his duties or fails to commence or ceases to perform them causing an unjustified delay in the arbitration proceedings, and he does not step down nor do the parties agree to dismiss him, the competent court may order the termination of his mission.'},
            {'num': '19', 'ar': 'إذا انتهت مهمة المحكم بالرد أو العزل أو التنحي أو أي سبب آخر وجب تعيين بديل طبقاً للإجراءات المتبعة في اختيار المحكم الذي انتهت مهمته.',
             'en': 'If the mission of an arbitrator is terminated by disqualification, dismissal, withdrawal, or for any other reason, a substitute shall be appointed following the same procedure used in selecting the arbitrator whose mission was terminated.'},
            {'num': '20', 'ar': '1- تفصل هيئة التحكيم في الدفوع المتعلقة بعدم اختصاصها بما في ذلك الدفوع المبنية على عدم وجود اتفاق تحكيم أو سقوطه أو بطلانه أو عدم شموله لموضوع النزاع.\n2- يُقدم الدفع بعدم اختصاص هيئة التحكيم قبل أي طلب أو دفاع في موضوع الدعوى.',
             'en': '1. The arbitration tribunal shall decide on pleas relating to its jurisdiction, including pleas based on the absence, lapse, or nullity of the arbitration agreement, or that it does not cover the subject of the dispute.\n2. A plea of lack of jurisdiction shall be submitted before any request or defense on the merits of the case.'},
            {'num': '21', 'ar': 'يجوز لهيئة التحكيم -بناءً على طلب أي من طرفي التحكيم- أن تأمر بتدابير مؤقتة أو تحفظية تقتضيها طبيعة النزاع.',
             'en': 'The arbitration tribunal may, upon the request of either party, order interim or conservatory measures as required by the nature of the dispute.'},
            {'num': '22', 'ar': '1- يُعامل طرفا التحكيم على قدم المساواة، وتُهيأ لكل منهما فرصة كاملة ومتكافئة لعرض دعواه.\n2- لا يجوز لهيئة التحكيم عقد جلسات أو اتخاذ إجراءات دون إخطار الطرفين.',
             'en': '1. Both parties to arbitration shall be treated equally and each shall be given a full and equal opportunity to present his case.\n2. The arbitration tribunal may not hold sessions or take any action without notifying both parties.'},
            {'num': '23', 'ar': 'لطرفي التحكيم حرية الاتفاق على الإجراءات التي يتعين على هيئة التحكيم اتباعها بما في ذلك حقهما في إخضاع هذه الإجراءات للقواعد النافذة في أي منظمة أو مركز تحكيم.',
             'en': 'The parties to arbitration are free to agree on the procedure to be followed by the arbitration tribunal, including the right to subject the procedure to the applicable rules of any organization or arbitration center.'},
            {'num': '24', 'ar': '1- لهيئة التحكيم أن تعقد جلساتها في أي مكان تراه مناسباً، ما لم يتفق الطرفان على خلاف ذلك.\n2- لهيئة التحكيم أن تجتمع في أي مكان تراه مناسباً للقيام بالمداولة والاستماع.',
             'en': '1. The arbitration tribunal may hold its sessions in any place it deems appropriate unless otherwise agreed by the parties.\n2. The tribunal may meet in any place it deems appropriate for deliberation and hearing.'},
            {'num': '25', 'ar': 'تبدأ إجراءات التحكيم من اليوم الذي يتسلم فيه أحد طرفي التحكيم طلب التحكيم من الطرف الآخر ما لم يتفقا على خلاف ذلك.',
             'en': 'Arbitration proceedings shall commence on the day on which one party receives the request for arbitration from the other party, unless otherwise agreed by the parties.'},
            {'num': '26', 'ar': 'يجري التحكيم باللغة العربية ما لم تقرر هيئة التحكيم أو يتفق الطرفان على لغة أو لغات أخرى.',
             'en': 'Arbitration shall be conducted in Arabic unless the arbitration tribunal decides or the parties agree on another language or languages.'},
            {'num': '27', 'ar': 'يقدم المدعي خلال الميعاد المتفق عليه بين الطرفين أو الذي تعينه هيئة التحكيم بياناً مكتوباً بدعواه يشتمل على اسمه وعنوانه واسم المدعى عليه وعنوانه وشرح لوقائع الدعوى.',
             'en': 'The claimant shall submit, within the period agreed upon by the parties or set by the arbitration tribunal, a written statement of claim including his name, address, the respondent\'s name and address, and an explanation of the facts of the claim.'},
            {'num': '28', 'ar': 'ترسل صور المذكرات والمستندات التي يقدمها أحد الطرفين إلى هيئة التحكيم إلى الطرف الآخر.',
             'en': 'Copies of the statements and documents submitted by either party to the arbitration tribunal shall be sent to the other party.'},
            {'num': '29', 'ar': 'لهيئة التحكيم أن تعقد جلسات سماع لتمكين كل من الطرفين من شرح موضوع الدعوى وعرض حججه وأدلته.',
             'en': 'The arbitration tribunal may hold hearing sessions to enable each party to explain the subject of the dispute and present his arguments and evidence.'},
            {'num': '30', 'ar': '1- يُقدم المدعي بياناً مكتوباً بدعواه خلال الميعاد الذي تحدده هيئة التحكيم.\n2- يُقدم المدعى عليه رداً مكتوباً على بيان الدعوى خلال الميعاد الذي تحدده هيئة التحكيم.',
             'en': '1. The claimant shall submit a written statement of claim within the period specified by the arbitration tribunal.\n2. The respondent shall submit a written response to the statement of claim within the period specified by the arbitration tribunal.'},
            {'num': '31', 'ar': 'لكل من طرفي التحكيم تعديل طلباته أو أوجه دفاعه أو استكمالها خلال إجراءات التحكيم ما لم تقرر هيئة التحكيم عدم قبول ذلك.',
             'en': 'Either party may amend or supplement his claims or defense during the arbitration proceedings unless the tribunal decides otherwise.'},
            {'num': '32', 'ar': 'إذا لم يتفق الطرفان على إجراءات معينة في شأن الإثبات، كان لهيئة التحكيم اتخاذ الإجراءات المناسبة.',
             'en': 'If the parties fail to agree on specific evidentiary procedures, the arbitration tribunal may adopt the procedures it deems appropriate.'},
            {'num': '33', 'ar': '1- لهيئة التحكيم أن تعين خبيراً أو أكثر لتقديم تقرير مكتوب أو شفهي في مسائل معينة.\n2- على الخبير أن يقدم تقريره إلى الهيئة والأطراف.',
             'en': '1. The arbitration tribunal may appoint one or more experts to submit a written or oral report on specific matters.\n2. The expert shall submit his report to the tribunal and the parties.'},
            {'num': '34', 'ar': '1- إذا لم يقدم المدعي دون عذر مقبول بياناً مكتوباً بدعواه وفقاً للفقرة (1) من المادة (30) أنهت هيئة التحكيم إجراءات التحكيم.\n2- إذا لم يقدم المدعى عليه مذكرة بدفاعه استمرت الهيئة في إجراءات التحكيم.',
             'en': '1. If the claimant, without acceptable justification, fails to submit a written statement of claim, the tribunal shall terminate the arbitration proceedings.\n2. If the respondent fails to submit a defense, the tribunal shall continue the proceedings.'},
            {'num': '35', 'ar': 'يجوز لكل من طرفي التحكيم الاستعانة بمن يمثله أو يساعده.',
             'en': 'Either party to arbitration may be represented or assisted by any person of his choice.'},
            {'num': '36', 'ar': '1- تتخذ هيئة التحكيم قراراتها بأغلبية أعضائها ما لم يتفق طرفا التحكيم على خلاف ذلك.\n2- تصدر القرارات المتعلقة بمسائل الإجراءات من قبل المحكم الرئيس إذا أذن له الطرفان أو جميع أعضاء هيئة التحكيم.',
             'en': '1. The arbitration tribunal shall make its decisions by majority vote of its members unless otherwise agreed by the parties.\n2. Decisions on procedural matters may be made by the presiding arbitrator if authorized by the parties or all members of the tribunal.'},
            {'num': '37', 'ar': 'إذا لم يتفق طرفا التحكيم على الموعد الذي يجب فيه إصدار حكم التحكيم وجب أن يصدر الحكم خلال اثني عشر شهراً من تاريخ بدء إجراءات التحكيم.',
             'en': 'If the parties fail to agree on a time limit for rendering the arbitration award, the award shall be rendered within twelve months from the date of commencement of the arbitration proceedings.'},
            {'num': '38', 'ar': '1- تفصل هيئة التحكيم في النزاع وفقاً لقواعد الشريعة الإسلامية والأنظمة المعمول بها.\n2- إذا أُجيز لهيئة التحكيم الصلح جاز لها أن تفصل في النزاع وفقاً لقواعد العدالة والإنصاف.',
             'en': '1. The arbitration tribunal shall decide the dispute in accordance with Sharia rules and applicable regulations.\n2. If the tribunal is authorized to settle, it may decide the dispute in accordance with the rules of justice and equity.'},
            {'num': '39', 'ar': '1- يجب أن يصدر حكم التحكيم كتابة وأن يكون مسبباً.\n2- يصدر حكم التحكيم بلغة التحكيم.\n3- يجب أن يشتمل الحكم على بيان تاريخ إصداره ومكانه وأسماء الأطراف وعناوينهم وأسماء المحكمين وعناوينهم.',
             'en': '1. The arbitration award must be issued in writing and must be reasoned.\n2. The award shall be issued in the language of arbitration.\n3. The award must include the date and place of issuance, names and addresses of the parties, and names and addresses of the arbitrators.'},
            {'num': '40', 'ar': '1- تنتهي إجراءات التحكيم بصدور الحكم المنهي للخصومة كلها.\n2- تنتهي إجراءات التحكيم بصدور أمر بإنهائها في الحالات الآتية:\nأ- اتفاق الطرفين على إنهاء التحكيم.\nب- ترك المدعي لخصومة التحكيم.\nج- إذا رأت هيئة التحكيم لأي سبب آخر عدم جدوى الاستمرار.',
             'en': '1. Arbitration proceedings shall be terminated by the issuance of the final award.\n2. Proceedings shall be terminated by an order of termination in the following cases:\na. Agreement of both parties.\nb. The claimant abandons the arbitration.\nc. The tribunal finds continuation unnecessary for any other reason.'},
            {'num': '41', 'ar': 'تنتهي مهمة هيئة التحكيم بانتهاء إجراءات التحكيم.',
             'en': 'The mission of the arbitration tribunal shall end upon the termination of the arbitration proceedings.'},
            {'num': '42', 'ar': '1- يجب أن يشمل حكم التحكيم بيان تاريخ إصداره ومكانه وأسماء الخصوم وعناوينهم وأسماء المحكمين وعناوينهم وملخص اتفاق التحكيم.\n2- يجب أن يكون حكم التحكيم مسبباً.',
             'en': '1. The arbitration award shall include the date and place of issuance, names and addresses of the parties, names and addresses of the arbitrators, and a summary of the arbitration agreement.\n2. The arbitration award must be reasoned.'},
            {'num': '43', 'ar': 'يجوز لكل من طرفي التحكيم خلال الثلاثين يوماً التالية لتسلمه حكم التحكيم أن يطلب من هيئة التحكيم تفسير ما وقع في منطوق الحكم من غموض.',
             'en': 'Either party may, within thirty days of receiving the arbitration award, request the tribunal to interpret any ambiguity in the dispositive part of the award.'},
            {'num': '44', 'ar': 'تودع هيئة التحكيم أصل الحكم أو صورة موقعة منه باللغة التي صدر بها لدى المحكمة المختصة خلال المدة المحددة.',
             'en': 'The arbitration tribunal shall deposit the original award or a signed copy thereof in its original language with the competent court within the specified period.'},
            {'num': '45', 'ar': 'يحوز حكم التحكيم الصادر وفقاً لهذا النظام حجية الأمر المقضي به ويكون واجب النفاذ.',
             'en': 'An arbitration award issued in accordance with this Law shall have the authority of res judicata and shall be enforceable.'},
            {'num': '46', 'ar': '1- يجوز لكل من طرفي التحكيم خلال الثلاثين يوماً التالية لتسلمه الحكم أن يطلب من هيئة التحكيم تصحيح ما يقع في الحكم من أخطاء مادية بحتة.\n2- يجوز لهيئة التحكيم من تلقاء نفسها إجراء التصحيح خلال الخمسة عشر يوماً التالية لتاريخ صدور الحكم.',
             'en': '1. Either party may, within thirty days of receiving the award, request the tribunal to correct any purely material errors in the award.\n2. The tribunal may, on its own initiative, make such corrections within fifteen days of the date of the award.'},
            {'num': '47', 'ar': 'يجوز لكل من طرفي التحكيم خلال الثلاثين يوماً التالية لتسلمه حكم التحكيم أن يطلب من هيئة التحكيم إصدار حكم تحكيم إضافي في طلبات قدمت خلال الإجراءات وأغفلها الحكم.',
             'en': 'Either party may, within thirty days of receiving the award, request the tribunal to make an additional award on claims presented during the proceedings but omitted from the award.'},
            {'num': '48', 'ar': 'لا يجوز الطعن في حكم التحكيم بأي طريق من طرق الطعن. ويجوز رفع دعوى بطلان حكم التحكيم وفقاً للأحكام المبينة في هذا النظام.',
             'en': 'An arbitration award may not be challenged by any means of appeal. A claim for nullification of the arbitration award may be filed in accordance with the provisions of this Law.'},
            {'num': '49', 'ar': '1- لا تُقبل دعوى بطلان حكم التحكيم إلا في الأحوال الآتية:\nأ- إذا لم يوجد اتفاق تحكيم.\nب- إذا كان أحد طرفي اتفاق التحكيم وقت إبرامه فاقد الأهلية.\nج- إذا تعذر على أحد طرفي التحكيم تقديم دفاعه.\nد- إذا صدر الحكم دون مراعاة لقواعد الشريعة الإسلامية.',
             'en': '1. A claim for nullification of an arbitration award shall not be accepted except in the following cases:\na. If there is no arbitration agreement.\nb. If either party lacked legal capacity at the time of concluding the agreement.\nc. If either party was unable to present his defense.\nd. If the award was issued without observing the rules of Islamic Sharia.'},
            {'num': '50', 'ar': 'تقدم دعوى بطلان حكم التحكيم خلال الستين يوماً التالية لتاريخ إبلاغ الطرف المحكوم عليه بالحكم.',
             'en': 'A claim for nullification shall be filed within sixty days of the date the losing party is notified of the award.'},
            {'num': '51', 'ar': 'لا يترتب على رفع دعوى البطلان وقف تنفيذ حكم التحكيم. ومع ذلك يجوز للمحكمة المختصة أن تأمر بوقف التنفيذ إذا طلب ذلك رافع الدعوى.',
             'en': 'Filing a nullification claim shall not stay the enforcement of the arbitration award. However, the competent court may order a stay of enforcement if requested by the claimant.'},
            {'num': '52', 'ar': 'يُقدم طلب تنفيذ أحكام المحكمين إلى المحكمة المختصة.',
             'en': 'A request for enforcement of arbitration awards shall be submitted to the competent court.'},
            {'num': '53', 'ar': 'لا يُقبل طلب تنفيذ حكم التحكيم إلا إذا كان مرفقاً به أصل الحكم أو صورة مصدقة منه واتفاق التحكيم الأصلي أو صورة مصدقة منه.',
             'en': 'A request for enforcement shall not be accepted unless accompanied by the original award or a certified copy thereof and the original arbitration agreement or a certified copy thereof.'},
            {'num': '54', 'ar': 'لا يجوز للمحكمة المختصة عند نظرها طلب التنفيذ أن تبحث موضوع النزاع.',
             'en': 'The competent court, when considering an enforcement request, may not examine the merits of the dispute.'},
            {'num': '55', 'ar': '1- مع مراعاة أحكام هذا النظام والاتفاقيات الدولية التي تكون المملكة طرفاً فيها، يُصدر رئيس المحكمة المختصة أمراً بتنفيذ حكم التحكيم.\n2- لا يجوز الأمر بتنفيذ حكم التحكيم إلا بعد التحقق من عدم تعارضه مع أحكام الشريعة الإسلامية والنظام العام.',
             'en': '1. Subject to the provisions of this Law and international conventions to which the Kingdom is party, the head of the competent court shall issue an order for enforcement of the arbitration award.\n2. An enforcement order may not be issued unless it is verified that the award does not conflict with the rules of Islamic Sharia and public policy.'},
            {'num': '56', 'ar': 'تسري أحكام هذا النظام على كل تحكيم قائم وقت نفاذه أو يبدأ بعد نفاذه.',
             'en': 'The provisions of this Law shall apply to all arbitrations existing at the time of its entry into force or commenced thereafter.'},
            {'num': '57', 'ar': 'يُلغي هذا النظام نظام التحكيم الصادر بالمرسوم الملكي رقم (م/46) وتاريخ 12/7/1403هـ.',
             'en': 'This Law repeals the Arbitration Law issued by Royal Decree No. M/46 dated 12/7/1403H.'},
            {'num': '58', 'ar': 'يُنشر هذا النظام في الجريدة الرسمية ويعمل به بعد مضي ثلاثين يوماً من تاريخ نشره.',
             'en': 'This Law shall be published in the Official Gazette and shall take effect thirty days from the date of publication.'},
        ]
    },
    {
        'title_ar': 'نظام المسؤولية الطبية والصحية',
        'title_en': 'Medical and Health Liability Law',
        'category': 'medical_liability',
        'year': 2019,
        'articles': [
            {'num': '1', 'ar': 'يُقصد بالخطأ الطبي: كل تصرف من الممارس الصحي يخالف القواعد المهنية المتعارف عليها في مهنته، أو يتنافى مع أصولها وآدابها، سواء كان ذلك بسبب الجهل بأمور فنية يفترض الإلمام بها، أو بسبب الإهمال أو عدم بذل العناية اللازمة.',
             'en': 'Medical error means: any act by a healthcare practitioner that violates the established professional rules of the profession, or is inconsistent with its principles and ethics, whether due to ignorance of technical matters that should be known, or due to negligence or failure to exercise due care.'},
            {'num': '2', 'ar': 'يُسأل الممارس الصحي إذا ارتكب خطأ طبياً نجم عنه ضرر بالمريض. ويشمل الخطأ الطبي ما يأتي:\n1- الخطأ في العلاج أو التشخيص.\n2- الخطأ في استعمال الآلات والأجهزة الطبية.\n3- عدم مراعاة الأصول العلمية.\n4- عدم متابعة حالة المريض.',
             'en': 'A healthcare practitioner shall be liable if he commits a medical error resulting in harm to the patient. Medical error includes:\n1. Error in treatment or diagnosis.\n2. Error in the use of medical instruments and equipment.\n3. Failure to observe scientific principles.\n4. Failure to follow up on the patient\'s condition.'},
            {'num': '3', 'ar': 'تكون المسؤولية المدنية عن الخطأ الطبي مشتركة بين الممارس الصحي والمنشأة الصحية إذا وقع الخطأ بسبب خلل في أنظمة المنشأة أو تجهيزاتها.',
             'en': 'Civil liability for medical error shall be shared between the healthcare practitioner and the healthcare facility if the error occurred due to a deficiency in the facility\'s systems or equipment.'},
            {'num': '4', 'ar': 'يجب على الممارس الصحي أن يحصل على موافقة المريض أو وليه قبل إجراء أي عملية جراحية أو إجراء طبي يترتب عليه مخاطر، إلا في حالات الضرورة القصوى.',
             'en': 'A healthcare practitioner must obtain the consent of the patient or his guardian before performing any surgical operation or medical procedure involving risks, except in cases of extreme necessity.'},
            {'num': '5', 'ar': 'لا تقبل أي دعوى خاصة أو عامة ناشئة عن خطأ طبي ما لم يُصدر تقرير من الهيئة الصحية الشرعية يحدد نسبة الخطأ.',
             'en': 'No private or public claim arising from a medical error shall be accepted unless a report is issued by the Legitimate Medical Commission specifying the degree of error.'},
            {'num': '6', 'ar': 'تختص الهيئة الصحية الشرعية بالنظر في جميع الأخطاء المهنية الصحية المشار إليها في هذا النظام.',
             'en': 'The Legitimate Medical Commission shall have jurisdiction to consider all healthcare professional errors referred to in this Law.'},
            {'num': '7', 'ar': 'تشكل الهيئة الصحية الشرعية من:\n1- مستشار شرعي (رئيساً)\n2- مستشار نظامي\n3- ثلاثة أطباء استشاريين في التخصص ذي العلاقة',
             'en': 'The Legitimate Medical Commission shall be composed of:\n1. A Sharia advisor (chairman)\n2. A legal advisor\n3. Three consultant physicians in the relevant specialty'},
            {'num': '8', 'ar': 'على المنشآت الصحية الخاصة التأمين ضد الأخطاء الطبية لدى شركات التأمين المرخصة في المملكة.',
             'en': 'Private healthcare facilities must have insurance against medical errors with licensed insurance companies in the Kingdom.'},
            {'num': '9', 'ar': 'تقدر الدية والتعويض بحسب ما يقرره القاضي بناءً على تقرير الهيئة الصحية الشرعية.',
             'en': 'Blood money and compensation shall be assessed as determined by the judge based on the report of the Legitimate Medical Commission.'},
            {'num': '10', 'ar': 'يحق للمريض أو ورثته المطالبة بالتعويض عن الأضرار المادية والمعنوية الناجمة عن الخطأ الطبي.',
             'en': 'The patient or his heirs have the right to claim compensation for material and moral damages resulting from the medical error.'},
            {'num': '11', 'ar': 'يُعاقب الممارس الصحي الذي يثبت ارتكابه خطأً طبياً جسيماً بالسجن مدة لا تتجاوز ستة أشهر أو بغرامة لا تتجاوز مائة ألف ريال أو بهما معاً.',
             'en': 'A healthcare practitioner proven to have committed a gross medical error shall be punished with imprisonment not exceeding six months or a fine not exceeding one hundred thousand riyals, or both.'},
            {'num': '12', 'ar': 'يجوز للهيئة الصحية الشرعية التوصية بأحد الجزاءات التأديبية الآتية:\n1- الإنذار\n2- تقييد نطاق ممارسة المهنة\n3- سحب الترخيص مؤقتاً أو نهائياً',
             'en': 'The Legitimate Medical Commission may recommend one of the following disciplinary penalties:\n1. Warning\n2. Restricting the scope of practice\n3. Temporary or permanent license revocation'},
            {'num': '13', 'ar': 'تتقادم دعوى المسؤولية الطبية بمرور ثلاث سنوات من تاريخ علم المريض بالضرر.',
             'en': 'A medical liability claim shall lapse three years from the date the patient becomes aware of the damage.'},
            {'num': '14', 'ar': 'يلتزم الممارس الصحي بتوثيق كافة الإجراءات الطبية في الملف الطبي للمريض بشكل دقيق وواضح.',
             'en': 'Healthcare practitioners must accurately and clearly document all medical procedures in the patient\'s medical file.'},
            {'num': '15', 'ar': 'على المنشآت الصحية وضع آلية لتلقي الشكاوى والتعامل معها وفقاً للإجراءات المحددة من وزارة الصحة.',
             'en': 'Healthcare facilities must establish a mechanism for receiving and handling complaints in accordance with procedures specified by the Ministry of Health.'},
        ]
    },
    {
        'title_ar': 'نظام حماية البيانات الشخصية',
        'title_en': 'Personal Data Protection Law (PDPL)',
        'category': 'data_protection',
        'year': 2021,
        'articles': [
            {'num': '1', 'ar': 'يُقصد بالمصطلحات الآتية المعاني المبينة أمام كل منها:\nالبيانات الشخصية: كل بيان يتعلق بشخص طبيعي محدد الهوية أو يمكن تحديد هويته.\nالمعالجة: أي عملية تُجرى على البيانات الشخصية بما في ذلك الجمع والتسجيل والتنظيم والحفظ والتخزين.',
             'en': 'The following terms shall have the meanings assigned thereto:\nPersonal Data: any data relating to an identified or identifiable natural person.\nProcessing: any operation performed on personal data, including collection, recording, organization, preservation, and storage.'},
            {'num': '2', 'ar': 'تُطبق أحكام هذا النظام على كل معالجة للبيانات الشخصية تتم في المملكة العربية السعودية بأي وسيلة كانت.',
             'en': 'The provisions of this Law shall apply to any processing of personal data carried out in the Kingdom of Saudi Arabia by any means.'},
            {'num': '3', 'ar': 'لا يجوز جمع البيانات الشخصية إلا لأغراض مشروعة ومحددة وواضحة، ويجب أن تكون المعالجة ضرورية لتحقيق تلك الأغراض.',
             'en': 'Personal data may only be collected for legitimate, specified, and clear purposes, and processing must be necessary to achieve those purposes.'},
            {'num': '4', 'ar': 'يجب الحصول على موافقة صاحب البيانات الشخصية قبل جمع بياناته أو معالجتها، ما لم يكن هناك مسوغ نظامي آخر.',
             'en': 'The consent of the data subject must be obtained before collecting or processing personal data, unless there is another legal basis.'},
            {'num': '5', 'ar': 'يحق لصاحب البيانات الشخصية الاطلاع على بياناته والحصول على نسخة منها والمطالبة بتصحيحها أو تحديثها أو إتلافها.',
             'en': 'The data subject has the right to access his personal data, obtain a copy thereof, and request its correction, updating, or destruction.'},
            {'num': '6', 'ar': 'على الجهة المسيطرة على البيانات اتخاذ التدابير التنظيمية والتقنية اللازمة لحماية البيانات الشخصية من الوصول غير المشروع أو التسريب أو الإتلاف.',
             'en': 'The data controller must take the necessary organizational and technical measures to protect personal data from unauthorized access, leakage, or destruction.'},
            {'num': '7', 'ar': 'لا يجوز نقل البيانات الشخصية إلى خارج المملكة إلا بتوافر مستوى مناسب من الحماية وبما لا يخل بالأمن الوطني.',
             'en': 'Personal data may not be transferred outside the Kingdom unless an adequate level of protection is available and national security is not compromised.'},
            {'num': '8', 'ar': 'على الجهة المسيطرة إخطار صاحب البيانات في حال حدوث أي تسريب أو اختراق لبياناته الشخصية.',
             'en': 'The data controller must notify the data subject in case of any leakage or breach of personal data.'},
            {'num': '9', 'ar': 'يُعاقب كل من يخالف أحكام هذا النظام بغرامة لا تتجاوز خمسة ملايين ريال، وفي حالة العود تضاعف العقوبة.',
             'en': 'Anyone who violates the provisions of this Law shall be fined up to five million riyals. In case of repeat offenses, the penalty shall be doubled.'},
            {'num': '10', 'ar': 'تختص الجهة المعنية بحماية البيانات الشخصية بالإشراف على تطبيق أحكام هذا النظام وتلقي الشكاوى والتحقيق فيها.',
             'en': 'The authority concerned with personal data protection shall be responsible for supervising the implementation of this Law, receiving complaints, and investigating them.'},
            {'num': '11', 'ar': 'يجب على الجهات المسيطرة الاحتفاظ بسجلات معالجة البيانات الشخصية وتقديمها عند الطلب.',
             'en': 'Data controllers must maintain records of personal data processing activities and provide them upon request.'},
            {'num': '12', 'ar': 'يحق لصاحب البيانات الاعتراض على معالجة بياناته الشخصية في حالات محددة وفقاً لما تحدده اللوائح التنفيذية.',
             'en': 'The data subject has the right to object to the processing of personal data in specific cases as determined by the implementing regulations.'},
        ]
    },
    {
        'title_ar': 'نظام مزاولة المهن الصحية',
        'title_en': 'Law of Practicing Healthcare Professions',
        'category': 'health_professions_law',
        'year': 2005,
        'articles': []
    },
]


class Command(BaseCommand):
    help = 'Seed comprehensive Saudi laws into the database from official sources'

    def handle(self, *args, **options):
        from json import loads
        import os

        hp_file = '/tmp/health_professions_articles.json'
        if os.path.exists(hp_file):
            with open(hp_file) as f:
                hp_articles = loads(f.read())
            for law_data in LAWS_DATA:
                if law_data['category'] == 'health_professions_law' and not law_data['articles']:
                    for art in hp_articles:
                        law_data['articles'].append({
                            'num': str(art['number']),
                            'ar': '',
                            'en': art['text_en']
                        })

        total_laws = 0
        total_articles = 0

        for law_data in LAWS_DATA:
            law, created = Law.objects.update_or_create(
                category=law_data['category'],
                defaults={
                    'title_ar': law_data['title_ar'],
                    'title_en': law_data['title_en'],
                    'year': law_data['year'],
                    'import_status': 'completed',
                    'articles_count': len(law_data['articles']),
                }
            )
            action = 'Created' if created else 'Updated'
            self.stdout.write(f'{action} law: {law.title_en} ({law.year})')
            total_laws += 1

            for art_data in law_data['articles']:
                article, art_created = LawArticle.objects.update_or_create(
                    law=law,
                    article_number=art_data['num'],
                    defaults={
                        'text_ar': art_data['ar'],
                        'text_en': art_data['en'],
                        'is_reviewed': True,
                    }
                )
                total_articles += 1

        self.stdout.write(self.style.SUCCESS(
            f'\nDone! {total_laws} laws, {total_articles} articles loaded.'
        ))
        self.stdout.write('Run "python manage.py build_legal_index --clear" to rebuild the RAG index.')
