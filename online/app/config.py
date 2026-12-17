import os
def secure():
    return os.getenv('ENVIRONMENT', 'development') == 'production'
def models():
    return [s.strip() for s in os.getenv('OPENAI_MODELS', 'gpt-4.1-mini').split(',') if s.strip()]
ROLES = ('planning','programming','research','analysis','review','supervised')

def price(model, input_tokens, output_tokens):
    import json
    try:
        rates=json.loads(os.getenv('OPENAI_MODEL_PRICES','{}'))[model]
        incoming=float(rates['input']); outgoing=float(rates['output'])
        if incoming<0 or outgoing<0: return None
        return (input_tokens*incoming+output_tokens*outgoing)/1_000_000
    except (KeyError,TypeError,ValueError):
        return None
