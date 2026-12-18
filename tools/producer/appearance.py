"""The queue stores a resolved, immutable look for every new episode."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class Host(BaseModel):
    model_config=ConfigDict(extra="forbid")
    outfit:Literal["blazer","knit","shirt","hoodie","polo"]
    color:str=Field(pattern=r"^#[0-9a-fA-F]{6}$")
    headphones:bool=True
    glasses:bool=False

class Emma(Host):
    hair:Literal["loose","ponytail","bun"]="loose"
    earrings:bool=True

class Lucas(Host):
    hair:Literal["curly","short","swept"]="curly"
    glasses:bool=True
    watch:bool=False

class Look(BaseModel):
    model_config=ConfigDict(extra="forbid")
    background:Literal["paris","cafe","library","modern","apartment","christmas","summer"]="paris"
    lighting:Literal["sunset","day","night"]="sunset"
    emma:Emma=Field(default_factory=lambda:Emma(outfit="blazer",color="#f36954"))
    lucas:Lucas=Field(default_factory=lambda:Lucas(outfit="knit",color="#288989"))


def look(room,light,e,hue,hair,l,tint,cut,cans=True):
    return Look(background=room,lighting=light,
                emma=Emma(outfit=e,color=hue,hair=hair,headphones=cans),
                lucas=Lucas(outfit=l,color=tint,hair=cut,headphones=cans,watch=True))


PRESETS={
    "Paris at night":look("paris","night","knit","#ae6791","bun","blazer","#375c83","swept"),
    "Coffee break":look("cafe","day","shirt","#288782","ponytail","polo","#ba5e42","short",False),
    "After hours":look("modern","night","blazer","#d45368","loose","hoodie","#396f9c","curly"),
    "Reading room":look("library","sunset","knit","#d48a3d","ponytail","blazer","#286d65","swept"),
    "Morning in Paris":look("apartment","day","shirt","#527ca6","bun","knit","#973e46","short",False),
    "Original studio":Look(),
    "Summer terrace":look("summer","day","shirt","#db643e","ponytail","polo","#37849c","curly",False),
    "Christmas special":look("christmas","night","knit","#c23c41","bun","knit","#23816c","swept"),
}


def automatic(jobs):
    # Seasonal sets are available by choice outside the year-round rotation.
    rotation=list(PRESETS)[:6]
    last=next((j.get("look_name") for j in reversed(jobs) if j.get("look_name") in rotation),None)
    return rotation[(rotation.index(last)+1)%len(rotation)] if last else rotation[0]
