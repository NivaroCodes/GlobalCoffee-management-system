from pydantic import BaseModel 
from typing import Optional

class ProductBase(BaseModel):
  name: str
  price: int
  detail: str
  category_id: int
  is_available: bool = True

class CreateProduct(ProductBase):
  pass

class ProductUpdate(BaseModel):
  name: Optional[str] = None
  price: Optional[int] = None
  detail: Optional[str] = None
  category_id: Optional[int] = None
  is_available: Optional[bool] = None

