from dataclasses import dataclass


@dataclass(frozen=True)
class ProviderProfile:
    id: str
    vendor: str
    label: str
    base_url: str
    models: tuple[str, ...]
    protocol: str = "openai"
    subscription: bool = False


KIMI_MODELS = ("kimi-k2.6", "kimi-k2.5")
KIMI_CODE_MODELS = ("kimi-for-coding", "k3-256k", "k3", "kimi-for-coding-highspeed")
MIMO_MODELS = ("mimo-v2.5-pro", "mimo-v2.5")
MINIMAX_MODELS = ("MiniMax-M3", "MiniMax-M2.7", "MiniMax-M2.7-highspeed")
GLM_MODELS = ("glm-5.2", "glm-5", "glm-4.7")
DEFAULT_PROFILE = "kimi-cn"

PROFILES = {
    profile.id: profile
    for profile in (
        ProviderProfile(
            "openai",
            "GPT / OpenAI",
            "OpenAI API",
            "https://api.openai.com/v1",
            ("gpt-5.2", "gpt-5-mini", "gpt-4.1-mini"),
        ),
        ProviderProfile(
            "claude",
            "Claude / Anthropic",
            "Claude API",
            "https://api.anthropic.com/v1",
            ("claude-sonnet-5-5", "claude-opus-5-5", "claude-haiku-5-5"),
            "anthropic",
        ),
        ProviderProfile(
            "deepseek",
            "DeepSeek",
            "开放平台",
            "https://api.deepseek.com",
            ("deepseek-flash", "deepseek-v4-pro"),
        ),
        ProviderProfile(
            DEFAULT_PROFILE, "Kimi", "开放平台 · 国内", "https://api.moonshot.cn/v1", KIMI_MODELS
        ),
        ProviderProfile(
            "kimi-global", "Kimi", "开放平台 · 国际", "https://api.moonshot.ai/v1", KIMI_MODELS
        ),
        ProviderProfile(
            "kimi-code-cn",
            "Kimi",
            "Kimi Code · 国内",
            "https://api.kimi.com/coding/v1",
            KIMI_CODE_MODELS,
            subscription=True,
        ),
        ProviderProfile(
            "kimi-code-global",
            "Kimi",
            "Kimi Code · 国际",
            "https://api.kimi.ai/coding/v1",
            KIMI_CODE_MODELS,
            subscription=True,
        ),
        ProviderProfile(
            "mimo", "小米 MiMo", "按量付费", "https://api.xiaomimimo.com/v1", MIMO_MODELS
        ),
        *(
            ProviderProfile(
                f"mimo-plan-{region}",
                "小米 MiMo",
                f"Token Plan · {label}",
                f"https://token-plan-{region}.xiaomimimo.com/v1",
                MIMO_MODELS,
                subscription=True,
            )
            for region, label in (("cn", "中国"), ("sgp", "新加坡"), ("ams", "欧洲"))
        ),
        ProviderProfile(
            "gemini",
            "Gemini / Google",
            "Google AI Studio API",
            "https://generativelanguage.googleapis.com/v1beta/openai/",
            (
                "gemini-3.8-flash",
                "gemini-4-hydrogen",
                "gemini-3.6-flash",
                "gemini-3.5-flash-lite",
                "gemini-3.1-pro-preview",
            ),
        ),
        ProviderProfile(
            "glm-cn",
            "GLM / 智谱",
            "智谱开放平台",
            "https://open.bigmodel.cn/api/paas/v4",
            GLM_MODELS,
        ),
        ProviderProfile(
            "glm-global", "GLM / 智谱", "Z.ai 开放平台", "https://api.z.ai/api/paas/v4", GLM_MODELS
        ),
        *(
            ProviderProfile(
                f"minimax{suffix}{plan_suffix}",
                "MiniMax",
                f"{label} · {region}",
                f"https://{domain}/v1",
                MINIMAX_MODELS,
                subscription=bool(plan_suffix),
            )
            for suffix, domain, region in (
                ("-cn", "api.minimaxi.com", "国内"),
                ("-global", "api.minimax.io", "国际"),
            )
            for plan_suffix, label in (("", "按量付费"), ("-plan", "订阅套餐"))
        ),
        ProviderProfile(
            "opencode-openai",
            "OpenCode",
            "OpenCode Zen · OpenAI Chat",
            "https://opencode.ai/zen/v1",
            ("deepseek-v4-flash", "deepseek-v4-pro", "gpt-5", "kimi-k3", "glm-5.2"),
        ),
        ProviderProfile(
            "opencode-anthropic",
            "OpenCode",
            "OpenCode Zen · Anthropic",
            "https://opencode.ai/zen",
            ("claude-sonnet-4-8", "claude-opus-4-8", "claude-sonnet-5", "claude-opus-5"),
            "anthropic",
        ),
        ProviderProfile(
            "opencode-google",
            "OpenCode",
            "OpenCode Zen · Google",
            "https://opencode.ai/zen/v1",
            ("gemini-3-flash", "gemini-3.5-flash-lite"),
            "google-generative-ai",
        ),
        ProviderProfile(
            "opencode-responses",
            "OpenCode",
            "OpenCode Zen · Responses",
            "https://opencode.ai/zen/v1",
            ("gpt-5", "gpt-5.4", "gpt-5.6-luna", "gpt-5.6-sol", "grok-4.6"),
            "openai-responses",
        ),
        ProviderProfile(
            "custom",
            "自定义 API",
            "自定义请求地址与协议",
            "https://api.openai.com/v1",
            ("gpt-5", "deepseek-v4-flash", "claude-sonnet-4-8", "gemini-3-flash"),
        ),
    )
}
