import type { SupportedLanguage } from "@/types";

export interface UiCopy {
  nav: {
    brandSubtitle: string;
    home: string;
    documents: string;
    understand: string;
    startSpeaking: string;
    skipToContent: string;
  };
  a11y: {
    languageLabel: string;
    languageChanged: (label: string) => string;
    textSizeLabel: string;
    textSizeChanged: (size: string) => string;
    highContrast: string;
    highContrastOn: string;
    highContrastOff: string;
    sizeTitles: {
      normal: string;
      large: string;
      xlarge: string;
    };
  };
  home: {
    eyebrow: string;
    heroStart: string;
    heroItalic: string;
    heroSubtitle: string;
    ctaPrimary: string;
    ctaOpening: string;
    ctaSecondary: string;
    showcaseEyebrow: string;
    voiceReady: string;
    step1Title: string;
    step2Title: string;
    step3Title: string;
    demoRaw: string;
    demoClean: string;
    demoAnswer: string;
    libraryEyebrow: string;
    readyHeading: string;
    manageAllDocs: string;
    loadingWorkspace: string;
    noDocsTitle: string;
    noDocsSubtitle: string;
    pageSingular: string;
    pagePlural: string;
    ocrVerified: string;
    indexedSections: string;
    explainDoc: string;
    recentSessions: string;
    trustEyebrow: string;
    trustHeadingStart: string;
    trustHeadingItalic: string;
    trustCard1Title: string;
    trustCard1Body: string;
    trustCard2Title: string;
    trustCard2Body: string;
    trustCard3Title: string;
    trustCard3Body: string;
    activeEngines: string;
    faqHeadingStart: string;
    faqHeadingItalic: string;
    faqs: Array<{ q: string; a: string }>;
    module1Title: string;
    module1Body: string;
    module2Title: string;
    module2Body: string;
    module3Title: string;
    module3Body: string;
  };
  documents: {
    vaultEyebrow: string;
    heading: string;
    subtitle: string;
    loadingDocs: string;
    openingWorkspace: string;
    intakeEyebrow: string;
    intakeHeadingStart: string;
    intakeHeadingItalic: string;
    intakeSubtitle: string;
    tabFile: string;
    tabPaste: string;
    docNameOptional: string;
    docNamePlaceholder: string;
    chooseFile: string;
    uploadBtn: string;
    uploadingBtn: string;
    pasteTitleLabel: string;
    pasteTitlePlaceholder: string;
    pasteTextLabel: string;
    pasteTextPlaceholder: string;
    saveBtn: string;
    savingBtn: string;
    selectFileErr: string;
    pasteRequiredErr: string;
    emptyListTitle: string;
    emptyListSubtitle: string;
    yourDocsHeading: string;
    statusLabel: string;
    sectionsLabel: string;
    noticeLabel: string;
    errorLabel: string;
    askUnderstand: string;
    viewPages: string;
    hideText: string;
    reprocess: string;
    deleteBtn: string;
    extractedPages: string;
    pageLabel: string;
    methodLabel: string;
    ocrConfLabel: string;
  };
  understand: {
    eyebrow: string;
    defaultTitle: string;
    subtitle: string;
    manageDocs: string;
    loadingConv: string;
    activeDocLabel: string;
    selectDocPlaceholder: string;
    orTypeLabel: string;
    questionPlaceholder: string;
    askBtn: string;
    checkingBtn: string;
    readingStatus: string;
    youLabel: string;
    liveAiBadge: string;
    fallbackBadge: string;
    verifiedBadge: string;
    whatToDoNext: string;
    agentTraceLabel: string;
    listenBtn: string;
    pauseBtn: string;
    resumeBtn: string;
    replayBtn: string;
    speedLabel: string;
    speedSlow: string;
    speedNormal: string;
    speedFast: string;
    liveAudioBadge: string;
    browserVoiceBadge: string;
    citationsTitle: string;
    yourDocumentTag: string;
    verifiedRefTag: string;
    voiceEyebrow: string;
    voiceHeadingStart: string;
    voiceHeadingItalic: string;
    voiceSubtitle: string;
    tapToSpeak: string;
    stopTranscribe: string;
    refiningSpeech: string;
    listeningBadge: string;
    speakCalmly: string;
    confirmPromptFallback: string;
    rawSpeech: string;
    cleanedQuestion: string;
    verifySpans: string;
    editConfirmLabel: string;
    editConfirmPlaceholder: string;
    confirmAskBtn: string;
    cancelBtn: string;
  };
}

export const UI_COPY: Record<SupportedLanguage, UiCopy> = {
  en: {
    nav: {
      brandSubtitle: "Understand",
      home: "Home",
      documents: "My Documents",
      understand: "Understand",
      startSpeaking: "Start Speaking",
      skipToContent: "Skip to main content",
    },
    a11y: {
      languageLabel: "Select language",
      languageChanged: (label) => `Language changed to ${label}`,
      textSizeLabel: "Text size",
      textSizeChanged: (size) => `Text size set to ${size}`,
      highContrast: "High Contrast",
      highContrastOn: "High contrast enabled",
      highContrastOff: "High contrast disabled",
      sizeTitles: {
        normal: "Normal text size",
        large: "Large accessible text size",
        xlarge: "Extra large accessible text size",
      },
    },
    home: {
      eyebrow: "Voice-First Accessibility • Understand Module",
      heroStart: "Don't decode alone,",
      heroItalic: "just speak.",
      heroSubtitle:
        "Upload hospital discharge papers, bills, prescriptions, or pasted notices. Ask in English, Hindi, or Hinglish and get calm, verified explanations with exact page citations.",
      ctaPrimary: "Start Voice & Text Help",
      ctaOpening: "Opening...",
      ctaSecondary: "Upload or Manage Documents",
      showcaseEyebrow: "Live Speech Flow • Hindi, English & Hinglish",
      voiceReady: "Voice Ready",
      step1Title: "1. Natural Spoken Question",
      step2Title: "2. Cleaned & Number-Checked",
      step3Title: "3. Grounded Page Answer",
      demoRaw:
        "Umm... doctor ne wo... uhh... Metformin 500 mg kab lene bola hai aur uhh bill mein kitna baki hai?",
      demoClean:
        "Doctor ne Metformin 500 mg kab lene bola hai aur bill mein kitna baki hai?",
      demoAnswer:
        "1. Take Metformin 500 mg twice daily (morning and night after food) for 30 days (Page 1). 2. Remaining balance due at counter: Rs. 8,500 (Bill Page 1).",
      libraryEyebrow: "Your Document Library",
      readyHeading: "Ready to explain",
      manageAllDocs: "Manage all documents",
      loadingWorkspace: "Loading your workspace...",
      noDocsTitle: "No documents uploaded yet.",
      noDocsSubtitle: "Go to My Documents to upload a PDF, scan, photo, or pasted note.",
      pageSingular: "page",
      pagePlural: "pages",
      ocrVerified: "OCR Verified",
      indexedSections: "indexed sections",
      explainDoc: "Explain This Document",
      recentSessions: "Recent Sessions",
      trustEyebrow: "Grounded Trust & Privacy",
      trustHeadingStart: "Your documents",
      trustHeadingItalic: "stay yours.",
      trustCard1Title: "Per-User Isolation",
      trustCard1Body:
        "Every chunk, page, and vector search is scoped strictly to your user ID. Cross-user retrieval is blocked at both API and tool level.",
      trustCard2Title: "Citation Verified",
      trustCard2Body:
        "Every number, dosage, and date is checked against retrieved document pages before an answer is shown.",
      trustCard3Title: "Plain-Language Safety",
      trustCard3Body:
        "Explains documents clearly without diagnosing conditions or inventing instructions.",
      activeEngines: "Active Engines:",
      faqHeadingStart: "Good",
      faqHeadingItalic: "questions.",
      faqs: [
        {
          q: "What if I speak slowly, pause, or mix Hindi and English?",
          a: "AWAAZ handles pauses, Indian accents, and Hinglish code-switching. Hesitation fillers are cleaned up, while dates, amounts, and medicine dosages are flagged for your confirmation so nothing is misread.",
        },
        {
          q: "Can I use AWAAZ without speaking into a microphone?",
          a: "Yes. Every feature works completely with typed text, quick prompts, and readable numbered explanations with adjustable text sizes and High Contrast mode.",
        },
        {
          q: "Does AWAAZ invent medical advice or mix up other people's files?",
          a: "No. Every document is isolated to your user account. Answers are verified against retrieved page citations, and AWAAZ clearly states when information is missing.",
        },
      ],
      module1Title: "1. UNDERSTAND (Active)",
      module1Body:
        "Explain medical papers, bills, notices, and messages in simple Hindi, English, or Hinglish with verified page citations.",
      module2Title: "2. EXPRESS (Modular Slot)",
      module2Body: "Planned module for voice, text, and visual communication cards.",
      module3Title: "3. NAVIGATE (Modular Slot)",
      module3Body: "Planned module for accessible step-by-step guidance on everyday tasks.",
    },
    documents: {
      vaultEyebrow: "Private Document Vault",
      heading: "My Documents",
      subtitle:
        "Upload PDFs, scanned bills, photos, or paste text. AWAAZ reads each page and saves citations privately for your account.",
      loadingDocs: "Loading documents...",
      openingWorkspace: "Opening your Understand workspace...",
      intakeEyebrow: "Document Intake",
      intakeHeadingStart: "Add a document",
      intakeHeadingItalic: "or message",
      intakeSubtitle: "Supports PDF, scanned PDF, JPG/PNG photos, or pasted SMS/letter text.",
      tabFile: "Upload File",
      tabPaste: "Paste Text",
      docNameOptional: "Document Name (optional)",
      docNamePlaceholder: "e.g., CityCare Discharge Summary",
      chooseFile: "Choose PDF, Photo (JPG/PNG), or Text file",
      uploadBtn: "Upload & Understand",
      uploadingBtn: "Reading & Indexing Document...",
      pasteTitleLabel: "Title",
      pasteTitlePlaceholder: "e.g., Bank SMS or Clinic Prescription",
      pasteTextLabel: "Paste the text here",
      pasteTextPlaceholder: "Paste hospital instructions, SMS alert, or notice...",
      saveBtn: "Save & Understand",
      savingBtn: "Saving & Indexing...",
      selectFileErr: "Please select a PDF, image, or text file first.",
      pasteRequiredErr: "Please enter both a title and text content.",
      emptyListTitle: "No documents yet",
      emptyListSubtitle:
        "Upload a hospital discharge summary, bill, photo, or pasted message above to begin.",
      yourDocsHeading: "Your Documents",
      statusLabel: "Status:",
      sectionsLabel: "sections",
      noticeLabel: "Notice:",
      errorLabel: "Error:",
      askUnderstand: "Ask & Understand",
      viewPages: "View Pages",
      hideText: "Hide Text",
      reprocess: "Reprocess",
      deleteBtn: "Delete",
      extractedPages: "Extracted Pages",
      pageLabel: "Page",
      methodLabel: "Method:",
      ocrConfLabel: "OCR Confidence:",
    },
    understand: {
      eyebrow: "Understand Workspace",
      defaultTitle: "Understand Session",
      subtitle:
        "Ask any question by voice or text. Every factual answer links back to exact document pages.",
      manageDocs: "Manage Documents",
      loadingConv: "Loading your conversation...",
      activeDocLabel: "Active Document",
      selectDocPlaceholder: "Select a document...",
      orTypeLabel: "Or Type Your Question",
      questionPlaceholder: "Ask about medicines, dates, bills, or test numbers...",
      askBtn: "Ask AWAAZ",
      checkingBtn: "Checking...",
      readingStatus: "Reading your document and verifying exact page citations...",
      youLabel: "You",
      liveAiBadge: "Live Gemini AI",
      fallbackBadge: "Grounded Extractive Fallback",
      verifiedBadge: "Verified Citations",
      whatToDoNext: "What To Do Next",
      agentTraceLabel: "Agent Execution Trace",
      listenBtn: "Listen to explanation",
      pauseBtn: "Pause",
      resumeBtn: "Resume",
      replayBtn: "Replay",
      speedLabel: "Speed:",
      speedSlow: "Slow",
      speedNormal: "Normal",
      speedFast: "Fast",
      liveAudioBadge: "Gemini Voice Audio",
      browserVoiceBadge: "Browser voice synthesis active",
      citationsTitle: "Source Citations",
      yourDocumentTag: "Your Document",
      verifiedRefTag: "Verified Reference",
      voiceEyebrow: "Voice-First Speech Studio",
      voiceHeadingStart: "Don't type,",
      voiceHeadingItalic: "just speak.",
      voiceSubtitle:
        "Speak naturally in English, Hindi, or Hinglish. Filler words are cleaned automatically while keeping numbers exact.",
      tapToSpeak: "Tap to Speak",
      stopTranscribe: "Stop & Transcribe",
      refiningSpeech: "Refining Speech...",
      listeningBadge: "Listening",
      speakCalmly: "Speak calmly — pauses are welcome.",
      confirmPromptFallback: "Please review your cleaned transcript before sending:",
      rawSpeech: "Raw Speech",
      cleanedQuestion: "Cleaned Question",
      verifySpans: "Numbers/dates to verify:",
      editConfirmLabel: "Edit or confirm your question:",
      editConfirmPlaceholder: "Type or correct your question here",
      confirmAskBtn: "Confirm & Ask",
      cancelBtn: "Cancel",
    },
  },
  hi: {
    nav: {
      brandSubtitle: "समझें",
      home: "होम",
      documents: "मेरे दस्तावेज़",
      understand: "समझें",
      startSpeaking: "बोलना शुरू करें",
      skipToContent: "मुख्य सामग्री पर जाएं",
    },
    a11y: {
      languageLabel: "भाषा चुनें",
      languageChanged: (label) => `भाषा ${label} में बदल दी गई है`,
      textSizeLabel: "फ़ॉन्ट आकार",
      textSizeChanged: (size) => `फ़ॉन्ट आकार ${size} पर सेट किया गया`,
      highContrast: "हाई कॉन्ट्रास्ट",
      highContrastOn: "हाई कॉन्ट्रास्ट चालू है",
      highContrastOff: "हाई कॉन्ट्रास्ट बंद है",
      sizeTitles: {
        normal: "सामान्य टेक्स्ट आकार",
        large: "बड़ा सुलभ टेक्स्ट आकार",
        xlarge: "अतिरिक्त बड़ा सुलभ टेक्स्ट आकार",
      },
    },
    home: {
      eyebrow: "वॉइस-फ़र्स्ट एक्सेसिबिलिटी • समझें मॉड्यूल",
      heroStart: "अकेले न उलझें,",
      heroItalic: "बस बोलें।",
      heroSubtitle:
        "अस्पताल के डिस्चार्ज पेपर, बिल, डॉक्टर की पर्ची या किसी संदेश को अपलोड करें। हिन्दी, अंग्रेज़ी या हिंग्लिश में पूछें और पेज नंबर के साथ शांत, सटीक उत्तर पाएं।",
      ctaPrimary: "बोलकर या लिखकर मदद पाएं",
      ctaOpening: "खुल रहा है...",
      ctaSecondary: "दस्तावेज़ अपलोड या प्रबंधित करें",
      showcaseEyebrow: "लाइव स्पीच फ़्लो • हिन्दी, अंग्रेज़ी और हिंग्लिश",
      voiceReady: "आवाज़ तैयार",
      step1Title: "1. स्वाभाविक बोला गया सवाल",
      step2Title: "2. साफ़ और नंबर-जाँचा गया",
      step3Title: "3. पेज प्रमाण के साथ उत्तर",
      demoRaw:
        "उम्म... डॉक्टर ने वो... उह... Metformin 500 mg कब लेने बोला है और उह बिल में कितना बाकी है?",
      demoClean:
        "डॉक्टर ने Metformin 500 mg कब लेने बोला है और बिल में कितना बाकी है?",
      demoAnswer:
        "1. Metformin 500 mg 30 दिनों तक दिन में दो बार (सुबह और रात खाने के बाद) लें (पेज 1)। 2. काउंटर पर बकाया राशि: Rs. 8,500 (बिल पेज 1)।",
      libraryEyebrow: "आपकी दस्तावेज़ लाइब्रेरी",
      readyHeading: "समझाने के लिए तैयार",
      manageAllDocs: "सभी दस्तावेज़ देखें",
      loadingWorkspace: "आपका कार्यक्षेत्र लोड हो रहा है...",
      noDocsTitle: "अभी कोई दस्तावेज़ अपलोड नहीं है।",
      noDocsSubtitle: "PDF, स्कैन, फ़ोटो या टेक्स्ट जोड़ने के लिए 'मेरे दस्तावेज़' पर जाएं।",
      pageSingular: "पेज",
      pagePlural: "पेज",
      ocrVerified: "OCR सत्यापित",
      indexedSections: "इंडेक्स किए गए भाग",
      explainDoc: "इस दस्तावेज़ को समझाएं",
      recentSessions: "हाल के सत्र",
      trustEyebrow: "भरोसा और गोपनीयता",
      trustHeadingStart: "आपके दस्तावेज़",
      trustHeadingItalic: "सिर्फ़ आपके रहते हैं।",
      trustCard1Title: "प्राइवेट यूज़र सुरक्षा",
      trustCard1Body:
        "हर भाग, पेज और खोज केवल आपके खाते तक सीमित रहती है। किसी अन्य यूज़र की फ़ाइल तक पहुँच पूरी तरह बंद है।",
      trustCard2Title: "पेज नंबर से सत्यापित",
      trustCard2Body:
        "उत्तर दिखाने से पहले हर संख्या, खुराक और तारीख की आपके दस्तावेज़ के पेजों से जाँच की जाती है।",
      trustCard3Title: "सरल भाषा में सुरक्षित मदद",
      trustCard3Body:
        "दस्तावेज़ों को आसान शब्दों में समझाता है—बिना कोई मेडिकल निदान या गलत सलाह बनाए।",
      activeEngines: "सक्रिय इंजन:",
      faqHeadingStart: "ज़रूरी",
      faqHeadingItalic: "सवाल-जवाब।",
      faqs: [
        {
          q: "अगर मैं धीरे बोलूं, रुकूं या हिन्दी-अंग्रेज़ी मिलाकर बोलूं तो क्या होगा?",
          a: "AWAAZ रुकने, भारतीय उच्चारण और हिंग्लिश को आसानी से समझता है। अनावश्यक शब्द हटा दिए जाते हैं, जबकि तारीख, राशि और दवा की मात्रा आपकी पुष्टि के लिए साफ़ दिखाई जाती है।",
        },
        {
          q: "क्या मैं बिना माइक के भी AWAAZ का उपयोग कर सकता हूँ?",
          a: "हाँ। हर सुविधा टाइप किए गए टेक्स्ट, त्वरित सवालों, बड़े फ़ॉन्ट आकार और हाई कॉन्ट्रास्ट मोड के साथ पूरी तरह काम करती है।",
        },
        {
          q: "क्या AWAAZ खुद से मेडिकल सलाह बनाता है या किसी और की फ़ाइल मिलाता है?",
          a: "नहीं। हर दस्तावेज़ आपके खाते में अलग सुरक्षित रहता है। सभी उत्तर पेज नंबर के साथ सत्यापित होते हैं, और जानकारी न होने पर AWAAZ साफ़ बता देता है।",
        },
      ],
      module1Title: "1. समझें / UNDERSTAND (सक्रिय)",
      module1Body:
        "मेडिकल पर्ची, बिल, नोटिस और संदेशों को पेज प्रमाण के साथ सरल हिन्दी, अंग्रेज़ी या हिंग्लिश में समझें।",
      module2Title: "2. व्यक्त करें / EXPRESS (मॉड्यूलर स्लॉट)",
      module2Body: "आवाज़, टेक्स्ट और विज़ुअल कम्युनिकेशन कार्ड्स के लिए आगामी मॉड्यूल।",
      module3Title: "3. मार्गदर्शन / NAVIGATE (मॉड्यूलर स्लॉट)",
      module3Body: "रोज़मर्रा के कामों के लिए आसान चरण-दर-चरण मार्गदर्शन हेतु आगामी मॉड्यूल।",
    },
    documents: {
      vaultEyebrow: "निजी दस्तावेज़ वॉल्ट",
      heading: "मेरे दस्तावेज़",
      subtitle:
        "PDF, स्कैन किए गए बिल, फ़ोटो अपलोड करें या टेक्स्ट पेस्ट करें। AWAAZ हर पेज पढ़कर आपके खाते में सुरक्षित सहेजता है।",
      loadingDocs: "दस्तावेज़ लोड हो रहे हैं...",
      openingWorkspace: "आपका समझें कार्यक्षेत्र खुल रहा है...",
      intakeEyebrow: "दस्तावेज़ जोड़ें",
      intakeHeadingStart: "नया दस्तावेज़",
      intakeHeadingItalic: "या संदेश जोड़ें",
      intakeSubtitle: "PDF, स्कैन PDF, JPG/PNG फ़ोटो या SMS/पत्र टेक्स्ट समर्थित है।",
      tabFile: "फ़ाइल अपलोड करें",
      tabPaste: "टेक्स्ट पेस्ट करें",
      docNameOptional: "दस्तावेज़ का नाम (वैकल्पिक)",
      docNamePlaceholder: "जैसे: CityCare डिस्चार्ज समरी",
      chooseFile: "PDF, फ़ोटो (JPG/PNG) या टेक्स्ट फ़ाइल चुनें",
      uploadBtn: "अपलोड करें और समझें",
      uploadingBtn: "दस्तावेज़ पढ़ा जा रहा है...",
      pasteTitleLabel: "शीर्षक",
      pasteTitlePlaceholder: "जैसे: बैंक SMS या क्लिनिक की पर्ची",
      pasteTextLabel: "यहाँ टेक्स्ट पेस्ट करें",
      pasteTextPlaceholder: "अस्पताल के निर्देश, SMS अलर्ट या नोटिस यहाँ पेस्ट करें...",
      saveBtn: "सहेजें और समझें",
      savingBtn: "सहेजा और इंडेक्स किया जा रहा है...",
      selectFileErr: "कृपया पहले कोई PDF, फ़ोटो या टेक्स्ट फ़ाइल चुनें।",
      pasteRequiredErr: "कृपया शीर्षक और टेक्स्ट दोनों लिखें।",
      emptyListTitle: "अभी कोई दस्तावेज़ नहीं है",
      emptyListSubtitle:
        "शुरू करने के लिए ऊपर अस्पताल का डिस्चार्ज पेपर, बिल, फ़ोटो या संदेश जोड़ें।",
      yourDocsHeading: "आपके दस्तावेज़",
      statusLabel: "स्थिति:",
      sectionsLabel: "भाग",
      noticeLabel: "सूचना:",
      errorLabel: "त्रुटि:",
      askUnderstand: "पूछें और समझें",
      viewPages: "पेज देखें",
      hideText: "टेक्स्ट छुपाएं",
      reprocess: "फिर से पढ़ें",
      deleteBtn: "हटाएं",
      extractedPages: "निकाले गए पेज",
      pageLabel: "पेज",
      methodLabel: "तरीका:",
      ocrConfLabel: "OCR सटीकता:",
    },
    understand: {
      eyebrow: "समझें कार्यक्षेत्र",
      defaultTitle: "समझें सत्र",
      subtitle:
        "आवाज़ या लिखकर कोई भी सवाल पूछें। हर तथ्यात्मक उत्तर सीधे दस्तावेज़ के पेजों से जुड़ा होता है।",
      manageDocs: "दस्तावेज़ प्रबंधित करें",
      loadingConv: "आपकी बातचीत लोड हो रही है...",
      activeDocLabel: "सक्रिय दस्तावेज़",
      selectDocPlaceholder: "दस्तावेज़ चुनें...",
      orTypeLabel: "या अपना सवाल लिखें",
      questionPlaceholder: "दवाइयों, तारीख, बिल या जांच नंबर के बारे में पूछें...",
      askBtn: "AWAAZ से पूछें",
      checkingBtn: "जाँच हो रही है...",
      readingStatus: "आपका दस्तावेज़ पढ़ा जा रहा है और पेज प्रमाण जांचे जा रहे हैं...",
      youLabel: "आप",
      liveAiBadge: "लाइव Gemini AI",
      fallbackBadge: "दस्तावेज़-आधारित एक्सट्रैक्टिव मोड",
      verifiedBadge: "सत्यापित प्रमाण",
      whatToDoNext: "आगे क्या करें",
      agentTraceLabel: "एजेंट निष्पादन विवरण",
      listenBtn: "व्याख्या सुनें",
      pauseBtn: "रोकें",
      resumeBtn: "जारी रखें",
      replayBtn: "फिर सुनें",
      speedLabel: "गति:",
      speedSlow: "धीमी",
      speedNormal: "सामान्य",
      speedFast: "तेज़",
      liveAudioBadge: "Gemini वॉइस ऑडियो",
      browserVoiceBadge: "ब्राउज़र आवाज़ सक्रिय",
      citationsTitle: "स्रोत प्रमाण",
      yourDocumentTag: "आपका दस्तावेज़",
      verifiedRefTag: "सत्यापित संदर्भ",
      voiceEyebrow: "वॉइस-फ़र्स्ट स्पीच स्टूडियो",
      voiceHeadingStart: "टाइप न करें,",
      voiceHeadingItalic: "बस बोलें।",
      voiceSubtitle:
        "हिन्दी, अंग्रेज़ी या हिंग्लिश में आराम से बोलें। अनावश्यक शब्द हटाए जाते हैं और संख्याएँ सटीक रखी जाती हैं।",
      tapToSpeak: "बोलने के लिए दबाएं",
      stopTranscribe: "रोकें और लिखें",
      refiningSpeech: "आवाज़ समझी जा रही है...",
      listeningBadge: "सुन रहा है",
      speakCalmly: "आराम से बोलें — बीच में रुक सकते हैं।",
      confirmPromptFallback: "भेजने से पहले अपने प्रश्न की पुष्टि करें:",
      rawSpeech: "मूल बोली गई बात",
      cleanedQuestion: "साफ़ किया गया सवाल",
      verifySpans: "जाँचने योग्य संख्या/तारीख:",
      editConfirmLabel: "अपना सवाल सुधारें या पुष्टि करें:",
      editConfirmPlaceholder: "यहाँ अपना सवाल लिखें या सुधारें",
      confirmAskBtn: "पुष्टि करें और पूछें",
      cancelBtn: "रद्द करें",
    },
  },
  hinglish: {
    nav: {
      brandSubtitle: "Samjho",
      home: "Home",
      documents: "Mere Documents",
      understand: "Samjho",
      startSpeaking: "Bolna Shuru Karein",
      skipToContent: "Main content par jaayein",
    },
    a11y: {
      languageLabel: "Bhasha chunein",
      languageChanged: (label) => `Bhasha ${label} set ho gayi hai`,
      textSizeLabel: "Text size",
      textSizeChanged: (size) => `Text size ${size} set ho gaya`,
      highContrast: "High Contrast",
      highContrastOn: "High contrast on hai",
      highContrastOff: "High contrast off hai",
      sizeTitles: {
        normal: "Normal text size",
        large: "Bada readable text size",
        xlarge: "Sabse bada accessible text size",
      },
    },
    home: {
      eyebrow: "Voice-First Accessibility • Understand Module",
      heroStart: "Akele mat uljho,",
      heroItalic: "bas bolo.",
      heroSubtitle:
        "Hospital discharge paper, bill, parchi ya koi bhi notice upload karein. English, Hindi ya Hinglish mein poochein aur exact page number ke saath aasaan jawaab paayein.",
      ctaPrimary: "Bolkar ya Likhkar Madad Paayein",
      ctaOpening: "Khul raha hai...",
      ctaSecondary: "Documents Upload ya Manage Karein",
      showcaseEyebrow: "Live Speech Flow • Hindi, English & Hinglish",
      voiceReady: "Voice Taiyaar",
      step1Title: "1. Normal Bola Gaya Sawaal",
      step2Title: "2. Saaf aur Number-Checked",
      step3Title: "3. Exact Page Proof Jawaab",
      demoRaw:
        "Umm... doctor ne wo... uhh... Metformin 500 mg kab lene bola hai aur uhh bill mein kitna baki hai?",
      demoClean:
        "Doctor ne Metformin 500 mg kab lene bola hai aur bill mein kitna baki hai?",
      demoAnswer:
        "1. Metformin 500 mg 30 din tak din mein do baar (subah aur raat khane ke baad) lein (Page 1). 2. Counter par baaki bill: Rs. 8,500 (Bill Page 1).",
      libraryEyebrow: "Aapki Document Library",
      readyHeading: "Samjhane ke liye taiyaar",
      manageAllDocs: "Saare documents dekhein",
      loadingWorkspace: "Aapka workspace load ho raha hai...",
      noDocsTitle: "Abhi koi document upload nahi hua hai.",
      noDocsSubtitle:
        "PDF, scan, photo ya pasted note daalne ke liye Mere Documents par jaayein.",
      pageSingular: "page",
      pagePlural: "pages",
      ocrVerified: "OCR Verified",
      indexedSections: "indexed sections",
      explainDoc: "Is Document ko Samjhao",
      recentSessions: "Haal Ke Sessions",
      trustEyebrow: "Bharosa aur Privacy",
      trustHeadingStart: "Aapke documents",
      trustHeadingItalic: "aapke paas hi rehte hain.",
      trustCard1Title: "Per-User Privacy",
      trustCard1Body:
        "Har chunk, page aur search sirf aapke account tak seemit hai. Kisi doosre user ki file access nahi ho sakti.",
      trustCard2Title: "Page Proof Verified",
      trustCard2Body:
        "Jawaab dikhane se pehle har number, dosage aur date ko aapke document ke pages se check kiya jaata hai.",
      trustCard3Title: "Simple Bhasha Safety",
      trustCard3Body:
        "Documents ko aasaan shabdon mein samjhata hai — bina medical diagnosis ya fake advice banaye.",
      activeEngines: "Active Engines:",
      faqHeadingStart: "Zaroori",
      faqHeadingItalic: "sawaal.",
      faqs: [
        {
          q: "Agar main dheere bolun, ruk-ruk ke bolun ya Hindi-English mix karun toh?",
          a: "AWAAZ pauses, Indian accent aur Hinglish ko aaraam se samajhta hai. Filler words hat jaate hain aur dates, paisa ya dawai ki matra confirm karne ke liye dikhayi jaati hai.",
        },
        {
          q: "Kya main bina mic ke bhi AWAAZ use kar sakta hoon?",
          a: "Haan. Har feature type kiye gaye sawaal, quick prompts, bade text size aur High Contrast mode ke saath poori tarah chalta hai.",
        },
        {
          q: "Kya AWAAZ khud se medical salah banata hai ya kisi aur ki file milata hai?",
          a: "Bilkul nahi. Har document sirf aapke account ke liye alag rehta hai. Har jawaab page citation se check hota hai aur jankari na hone par AWAAZ saaf bata deta hai.",
        },
      ],
      module1Title: "1. UNDERSTAND (Active)",
      module1Body:
        "Medical paper, bill, notice aur SMS ko verified page citations ke saath simple Hindi, English ya Hinglish mein samjhein.",
      module2Title: "2. EXPRESS (Modular Slot)",
      module2Body: "Voice, text aur visual communication cards ke liye aane wala module.",
      module3Title: "3. NAVIGATE (Modular Slot)",
      module3Body: "Rozmarra ke kaamon ke liye step-by-step guidance ka aane wala module.",
    },
    documents: {
      vaultEyebrow: "Private Document Vault",
      heading: "Mere Documents",
      subtitle:
        "PDF, scanned bill, photo upload karein ya text paste karein. AWAAZ har page padhkar aapke account mein safe save karta hai.",
      loadingDocs: "Documents load ho rahe hain...",
      openingWorkspace: "Aapka Samjho workspace khul raha hai...",
      intakeEyebrow: "Document Daalein",
      intakeHeadingStart: "Naya document",
      intakeHeadingItalic: "ya message jodein",
      intakeSubtitle: "PDF, scanned PDF, JPG/PNG photo ya SMS/letter text support karta hai.",
      tabFile: "File Upload Karein",
      tabPaste: "Text Paste Karein",
      docNameOptional: "Document ka Naam (optional)",
      docNamePlaceholder: "jaise: CityCare Discharge Summary",
      chooseFile: "PDF, Photo (JPG/PNG), ya Text file chunein",
      uploadBtn: "Upload Karein & Samjhein",
      uploadingBtn: "Document padha ja raha hai...",
      pasteTitleLabel: "Title",
      pasteTitlePlaceholder: "jaise: Bank SMS ya Clinic Parchi",
      pasteTextLabel: "Text yahan paste karein",
      pasteTextPlaceholder: "Hospital ke nirdesh, SMS alert ya notice yahan paste karein...",
      saveBtn: "Save & Samjhein",
      savingBtn: "Save aur index ho raha hai...",
      selectFileErr: "Pehle koi PDF, photo ya text file select karein.",
      pasteRequiredErr: "Kripya title aur text dono likhein.",
      emptyListTitle: "Abhi koi document nahi hai",
      emptyListSubtitle:
        "Shuru karne ke liye upar hospital discharge summary, bill, photo ya message upload karein.",
      yourDocsHeading: "Aapke Documents",
      statusLabel: "Status:",
      sectionsLabel: "sections",
      noticeLabel: "Notice:",
      errorLabel: "Error:",
      askUnderstand: "Poochein & Samjhein",
      viewPages: "Pages Dekhein",
      hideText: "Text Chhupayein",
      reprocess: "Dobara Padhein",
      deleteBtn: "Delete Karein",
      extractedPages: "Nikale Gaye Pages",
      pageLabel: "Page",
      methodLabel: "Method:",
      ocrConfLabel: "OCR Confidence:",
    },
    understand: {
      eyebrow: "Samjho Workspace",
      defaultTitle: "Samjho Session",
      subtitle:
        "Bolkar ya likhkar koi bhi sawaal poochein. Har factual jawaab seedhe document ke exact page se juda hota hai.",
      manageDocs: "Documents Manage Karein",
      loadingConv: "Aapki baatcheet load ho rahi hai...",
      activeDocLabel: "Active Document",
      selectDocPlaceholder: "Document chunein...",
      orTypeLabel: "Ya Apna Sawaal Type Karein",
      questionPlaceholder: "Dawai, date, bill ya report ke baare mein poochein...",
      askBtn: "AWAAZ se Poochein",
      checkingBtn: "Check ho raha hai...",
      readingStatus: "Aapka document padhkar exact page citations check ho rahe hain...",
      youLabel: "Aap",
      liveAiBadge: "Live Gemini AI",
      fallbackBadge: "Document-Based Grounded Mode",
      verifiedBadge: "Verified Citations",
      whatToDoNext: "Aage Kya Karein",
      agentTraceLabel: "Agent Execution Trace",
      listenBtn: "Jawaab sunein",
      pauseBtn: "Rokein",
      resumeBtn: "Chalu karein",
      replayBtn: "Dobara sunein",
      speedLabel: "Speed:",
      speedSlow: "Dheemi",
      speedNormal: "Normal",
      speedFast: "Tez",
      liveAudioBadge: "Gemini Voice Audio",
      browserVoiceBadge: "Browser voice active hai",
      citationsTitle: "Source Citations",
      yourDocumentTag: "Aapka Document",
      verifiedRefTag: "Verified Reference",
      voiceEyebrow: "Voice-First Speech Studio",
      voiceHeadingStart: "Type mat karo,",
      voiceHeadingItalic: "bas bolo.",
      voiceSubtitle:
        "English, Hindi ya Hinglish mein aaraam se bolein. Filler words hat jaate hain aur numbers bilkul exact rehte hain.",
      tapToSpeak: "Bolne ke liye Dabao",
      stopTranscribe: "Roko aur Likho",
      refiningSpeech: "Awaaz samjhi ja rahi hai...",
      listeningBadge: "Sun raha hoon",
      speakCalmly: "Aaraam se bolein — beech mein ruk sakte hain.",
      confirmPromptFallback: "Bhejne se pehle apna sawaal check kar lein:",
      rawSpeech: "Asli Boli Hui Baat",
      cleanedQuestion: "Saaf Sawaal",
      verifySpans: "Verify karne wale numbers/dates:",
      editConfirmLabel: "Apna sawaal sudharein ya confirm karein:",
      editConfirmPlaceholder: "Yahan apna sawaal likhein ya theek karein",
      confirmAskBtn: "Confirm Karein & Poochein",
      cancelBtn: "Cancel",
    },
  },
};

const GLOSS_RULES: Array<{
  pattern: RegExp;
  hi: string;
  hinglish: string;
}> = [
  { pattern: /\btwice daily\b|\bbd\b/i, hi: "दिन में दो बार", hinglish: "din mein do baar" },
  { pattern: /\bonce daily\b|\bod\b/i, hi: "दिन में एक बार", hinglish: "din mein ek baar" },
  { pattern: /\bthrice daily\b|\btds\b/i, hi: "दिन में तीन बार", hinglish: "din mein teen baar" },
  { pattern: /\bafter food\b|\bafter meal\b|\bpc\b/i, hi: "खाने के बाद", hinglish: "khane ke baad" },
  { pattern: /\bbefore breakfast\b|\bbefore food\b|\bac\b/i, hi: "खाने से पहले", hinglish: "khane se pehle" },
  { pattern: /\bmorning and night\b/i, hi: "सुबह और रात", hinglish: "subah aur raat" },
  { pattern: /\bnight\b|\bbedtime\b|\bhs\b/i, hi: "रात को सोते समय", hinglish: "raat ko sote samay" },
  { pattern: /\bbalance due\b|\bamount due\b/i, hi: "बकाया राशि", hinglish: "baaki payment" },
  { pattern: /\bfollow-?up\b/i, hi: "अगली डॉक्टर विजिट", hinglish: "agli doctor visit" },
  { pattern: /\bstop\b|\bavoid\b/i, hi: "रोकें / सावधानी", hinglish: "band karein / dhyan dein" },
];

export function localizeFallbackPoint(line: string, lang: SupportedLanguage): string {
  if (lang === "en") return line;
  const hints: string[] = [];
  for (const rule of GLOSS_RULES) {
    if (rule.pattern.test(line)) {
      const hint = lang === "hi" ? rule.hi : rule.hinglish;
      if (!hints.includes(hint)) hints.push(hint);
    }
  }
  if (hints.length === 0) return line;
  const prefix = lang === "hi" ? "अर्थ" : "Matlab";
  return `${line} — [${prefix}: ${hints.join(", ")}]`;
}
