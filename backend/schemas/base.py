from pydantic import BaseModel


class CamelModel(BaseModel):
    model_config = {
        "alias_generator": lambda x: ''.join(
            word.capitalize() if i > 0 else word
            for i, word in enumerate(x.split('_'))
        ),
        "populate_by_name": True,
    }