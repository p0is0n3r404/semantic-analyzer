"""
AI Integration Module
LLM ile davranışsal analiz için prompt şablonları ve entegrasyon
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from ..utils.logger import logger


@dataclass
class AIAnalysisRequest:
    """AI analiz isteği"""
    code_snippet: str
    context: str
    file_path: str
    change_type: Optional[str] = None  # 'added', 'modified', 'removed'
    suspicious_patterns: List[str] = None
    
    def __post_init__(self):
        if self.suspicious_patterns is None:
            self.suspicious_patterns = []


@dataclass
class AIAnalysisResponse:
    """AI analiz yanıtı"""
    verdict: str  # 'benign', 'suspicious', 'malicious'
    confidence: float  # 0.0 - 1.0
    reasoning: str
    identified_threats: List[str]
    recommendations: List[str]


class AIIntegration:
    """LLM entegrasyonu için modül"""
    
    # Ana prompt şablonu
    ANALYSIS_PROMPT_TEMPLATE = """
You are a cybersecurity expert analyzing code changes for potential malicious behavior.

**Task**: Analyze the following code change and determine if it contains backdoors, data exfiltration attempts, or other malicious behavior.

**Context**:
- File: {file_path}
- Change Type: {change_type}
- Detected Suspicious Patterns: {suspicious_patterns}

**Code to Analyze**:
```{language}
{code_snippet}
```

**Additional Context**:
{context}

**Analysis Instructions**:
1. Is this code change consistent with the library's main purpose?
2. Does it contain backdoor or data exfiltration attempts?
3. Pay special attention to:
   - Obfuscated (hidden) variable names
   - Unusual network connections
   - Sensitive file access (/etc/passwd, .env, etc.)
   - Dynamic code execution (eval, exec)
   - Encoding/decoding operations that might hide payloads

**Response Format**:
- Verdict: [benign/suspicious/malicious]
- Confidence: [0.0-1.0]
- Reasoning: [Your detailed analysis]
- Identified Threats: [List specific threats found]
- Recommendations: [Security recommendations]
"""
    
    DIFF_ANALYSIS_PROMPT = """
You are analyzing a code diff between two package versions to detect malicious changes.

**Version Comparison**:
- Old Version: {old_version}
- New Version: {new_version}

**Changes Detected**:
{changes_summary}

**Suspicious Indicators**:
{risk_indicators}

**Question**: Does this update introduce malicious behavior?

**Specifically look for**:
- New network connections combined with filesystem access (data exfiltration)
- New eval/exec usage in updates (code injection)
- Obfuscated code in otherwise clean updates
- Reading sensitive files (/etc/passwd) + network operations
- Cryptocurrency mining patterns
- Privilege escalation attempts

**Response Format**:
- Verdict: [safe_update/suspicious_update/malicious_update]
- Confidence: [0.0-1.0]
- Critical Findings: [List of critical security issues]
- Impact Assessment: [What damage could this cause?]
- Recommendation: [Should this update be blocked?]
"""
    
    OBFUSCATION_ANALYSIS_PROMPT = """
You are analyzing potentially obfuscated code for malicious intent.

**Obfuscated Code**:
```{language}
{code_snippet}
```

**Obfuscation Patterns Detected**:
{obfuscation_patterns}

**Questions**:
1. What is this code trying to hide?
2. What would be the de-obfuscated behavior?
3. Is this legitimate code protection or malicious hiding?

**Response Format**:
- Likely Purpose: [What does this code do?]
- Malicious Intent: [yes/no/unclear]
- Confidence: [0.0-1.0]
- Deobfuscation: [If possible, explain what the code does]
- Risk Level: [low/medium/high/critical]
"""
    
    BEHAVIORAL_PATTERN_PROMPT = """
You are analyzing a combination of suspicious behaviors in a package.

**Detected Behavioral Patterns**:
{behavioral_patterns}

**Code Examples**:
{code_examples}

**Combined Risk Factors**:
{risk_factors}

**Question**: When these behaviors occur together, what is the likely malicious intent?

**Common Attack Patterns**:
- **Data Exfiltration**: filesystem read + network send
- **Backdoor**: obfuscation + eval/exec + network
- **Credential Theft**: access sensitive files + network transmission
- **Supply Chain Attack**: legitimate library + hidden malicious code
- **Cryptomining**: CPU-intensive operations + network communication

**Response Format**:
- Attack Pattern: [Which pattern does this match?]
- Confidence: [0.0-1.0]
- Attack Vector: [How would the attack work?]
- Indicators of Compromise: [What to look for in logs]
- Mitigation: [How to protect against this?]
"""
    
    def __init__(self, llm_client: Optional[Any] = None):
        """
        Args:
            llm_client: LLM client (OpenAI, Anthropic, etc.) - opsiyonel
        """
        self.llm_client = llm_client
    
    def generate_code_analysis_prompt(self, request: AIAnalysisRequest, 
                                     language: str = 'python') -> str:
        """
        Kod analizi için prompt oluştur
        
        Args:
            request: AI analiz isteği
            language: Programlama dili
            
        Returns:
            Hazır prompt string
        """
        return self.ANALYSIS_PROMPT_TEMPLATE.format(
            file_path=request.file_path,
            change_type=request.change_type or 'unknown',
            suspicious_patterns=', '.join(request.suspicious_patterns) if request.suspicious_patterns else 'None',
            language=language,
            code_snippet=request.code_snippet,
            context=request.context
        )
    
    def generate_diff_analysis_prompt(self, old_version: str, new_version: str,
                                      changes_summary: str, risk_indicators: List[str]) -> str:
        """
        Diff analizi için prompt oluştur
        
        Args:
            old_version: Eski versiyon
            new_version: Yeni versiyon
            changes_summary: Değişiklik özeti
            risk_indicators: Risk göstergeleri
            
        Returns:
            Hazır prompt string
        """
        return self.DIFF_ANALYSIS_PROMPT.format(
            old_version=old_version,
            new_version=new_version,
            changes_summary=changes_summary,
            risk_indicators='\n'.join(f"- {r}" for r in risk_indicators)
        )
    
    def generate_obfuscation_analysis_prompt(self, code_snippet: str, 
                                            obfuscation_patterns: List[str],
                                            language: str = 'python') -> str:
        """
        Obfuscation analizi için prompt oluştur
        
        Args:
            code_snippet: Kod snippet'i
            obfuscation_patterns: Tespit edilen obfuscation pattern'leri
            language: Programlama dili
            
        Returns:
            Hazır prompt string
        """
        return self.OBFUSCATION_ANALYSIS_PROMPT.format(
            language=language,
            code_snippet=code_snippet,
            obfuscation_patterns='\n'.join(f"- {p}" for p in obfuscation_patterns)
        )
    
    def generate_behavioral_pattern_prompt(self, behavioral_patterns: List[str],
                                          code_examples: Dict[str, str],
                                          risk_factors: List[Dict[str, Any]]) -> str:
        """
        Davranışsal pattern analizi için prompt oluştur
        
        Args:
            behavioral_patterns: Tespit edilen davranış pattern'leri
            code_examples: Kod örnekleri
            risk_factors: Risk faktörleri
            
        Returns:
            Hazır prompt string
        """
        # Code examples formatla
        examples_text = "\n\n".join([
            f"**{name}**:\n```\n{code}\n```"
            for name, code in code_examples.items()
        ])
        
        # Risk factors formatla
        factors_text = "\n".join([
            f"- {f['name']} (Severity: {f['severity']}, Score: {f['score']})"
            for f in risk_factors
        ])
        
        return self.BEHAVIORAL_PATTERN_PROMPT.format(
            behavioral_patterns='\n'.join(f"- {p}" for p in behavioral_patterns),
            code_examples=examples_text,
            risk_factors=factors_text
        )
    
    def analyze_with_llm(self, prompt: str) -> Optional[AIAnalysisResponse]:
        """
        LLM ile analiz yap (gerçek implementasyon için LLM client gerekli)
        
        Args:
            prompt: Analiz prompt'u
            
        Returns:
            AI analiz yanıtı veya None
        """
        if not self.llm_client:
            logger.warning("LLM client not configured. Returning mock response.")
            return self._mock_response()
        
        try:
            # Gerçek LLM çağrısı burada yapılır
            # Örnek: OpenAI API, Anthropic Claude, etc.
            # response = self.llm_client.chat.completions.create(...)
            
            logger.info("Sending request to LLM...")
            # TODO: Implement actual LLM call
            
            return self._mock_response()
        
        except Exception as e:
            logger.error(f"LLM analysis failed: {e}")
            return None
    
    def _mock_response(self) -> AIAnalysisResponse:
        """Mock AI response (LLM olmadan test için)"""
        return AIAnalysisResponse(
            verdict='suspicious',
            confidence=0.75,
            reasoning='Mock response - LLM client not configured',
            identified_threats=['Unable to perform real analysis without LLM'],
            recommendations=['Configure LLM client for real analysis']
        )
    
    def batch_analyze(self, requests: List[AIAnalysisRequest], 
                     language: str = 'python') -> List[Optional[AIAnalysisResponse]]:
        """
        Birden fazla kod snippet'ini toplu analiz et
        
        Args:
            requests: Analiz istekleri listesi
            language: Programlama dili
            
        Returns:
            AI analiz yanıtları listesi
        """
        logger.section(f"AI Batch Analysis: {len(requests)} requests")
        
        responses = []
        
        for i, request in enumerate(requests, 1):
            logger.info(f"Analyzing request {i}/{len(requests)}: {request.file_path}")
            
            prompt = self.generate_code_analysis_prompt(request, language)
            response = self.analyze_with_llm(prompt)
            
            responses.append(response)
        
        return responses
    
    def create_analysis_report(self, responses: List[AIAnalysisResponse]) -> Dict[str, Any]:
        """
        AI analiz sonuçlarından rapor oluştur
        
        Args:
            responses: AI yanıtları
            
        Returns:
            Analiz raporu
        """
        valid_responses = [r for r in responses if r is not None]
        
        if not valid_responses:
            return {
                'summary': {
                    'total_analyzed': 0,
                    'malicious_count': 0,
                    'suspicious_count': 0,
                    'benign_count': 0
                },
                'analyses': []
            }
        
        malicious = [r for r in valid_responses if r.verdict == 'malicious']
        suspicious = [r for r in valid_responses if r.verdict == 'suspicious']
        benign = [r for r in valid_responses if r.verdict == 'benign']
        
        return {
            'summary': {
                'total_analyzed': len(valid_responses),
                'malicious_count': len(malicious),
                'suspicious_count': len(suspicious),
                'benign_count': len(benign),
                'average_confidence': sum(r.confidence for r in valid_responses) / len(valid_responses)
            },
            'analyses': [
                {
                    'verdict': r.verdict,
                    'confidence': r.confidence,
                    'reasoning': r.reasoning,
                    'identified_threats': r.identified_threats,
                    'recommendations': r.recommendations
                }
                for r in valid_responses
            ]
        }


# LLM entegrasyonu için yardımcı fonksiyonlar

def setup_openai_client(api_key: str):
    """
    OpenAI client'ı setup et
    
    Args:
        api_key: OpenAI API key
        
    Returns:
        OpenAI client
    """
    try:
        import openai
        openai.api_key = api_key
        return openai
    except ImportError:
        logger.error("openai package not installed. Run: pip install openai")
        return None


def setup_anthropic_client(api_key: str):
    """
    Anthropic Claude client'ı setup et
    
    Args:
        api_key: Anthropic API key
        
    Returns:
        Anthropic client
    """
    try:
        import anthropic
        return anthropic.Anthropic(api_key=api_key)
    except ImportError:
        logger.error("anthropic package not installed. Run: pip install anthropic")
        return None
