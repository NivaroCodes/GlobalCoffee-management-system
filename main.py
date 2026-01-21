import uvicorn 
from fastapi import FastAPI, HTTPException, Depends
from typing import Annotated
from pydantic import BaseModel, RootModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy import ForeignKey
from models.Category import CategoryCreate, CategoryUpdate
from models.Product import CreateProduct, ProductUpdate

engine = create_async_engine('sqlite+aiosqlite:///global_coffee.db')
create_async_session = async_sessionmaker(engine, expire_on_commit=False)

app = FastAPI()

async def get_session():
  async with create_async_session() as session:
    yield session

SessionDep = Annotated[AsyncSession, Depends(get_session)]

class Base(DeclarativeBase):
  pass

class Menu(Base):
  __tablename__ = "menu"
  id: Mapped[int] = mapped_column(primary_key=True)
  title: Mapped[str]

class Category(Base):
  __tablename__ = "categories"
  id: Mapped[int] = mapped_column(primary_key=True)
  name: Mapped[str]
  description: Mapped[str | None]

  products: Mapped[list["Product"]] = relationship("Product", back_populates="category")

class Product(Base):
  __tablename__ = "products"
  id: Mapped[int] = mapped_column(primary_key=True)
  name: Mapped[str]
  price: Mapped[int]
  detail: Mapped[str | None]
  is_available: Mapped[bool] = mapped_column(default=True)
  category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"))
  category: Mapped["Category"] = relationship("Category", back_populates="products")


@app.post("/create_db", tags=["⚙️ Settings"])
async def create_db():
  async with engine.begin() as conn:
    await conn.run_sync(Base.metadata.drop_all)
    await conn.run_sync(Base.metadata.create_all)

  async with create_async_session() as session:
    initial_menu = [
      Menu(title="Кофе"),
      Menu(title="Чай"),
      Menu(title="Сэндвич")
    ]
    cat_drinks = Category(name="Напитки", description="Горячие и холодные")
    cat_food = Category(name="Еда", description="Закуски и десерты")

    session.add_all([cat_drinks, cat_food])
    await session.flush() 
    initial_products = [
      Product(
        name = "Капучино",
        detail = "300 мл",
        price = 250,
        category_id=cat_drinks.id,
      ),
      Product(
        name = "Круассан",
        detail = "С шоколадом",
        price = 220,
        category_id = cat_food.id
      ),
    ]
    session.add_all(initial_menu)
    session.add_all(initial_products)
    await session.commit()
    return {"ok": True, "message": "База создана и заполнена!"}


@app.get("/menu", summary="Меню кофейни", tags=["📜Меню"])
async def read_menu(session: SessionDep):
  stmt = select(Menu)
  result = await session.execute(stmt)
  return result.scalars().all()

@app.get("/menu/all", tags=["📜Меню"])
async def show_all_menu(session: SessionDep):
  statement = select(Menu)
  result = await session.execute(statement)
  menu_list = result.scalars().all()

  if not menu_list:
    raise HTTPException(status_code=200, detail="[]")
  
  return menu_list

@app.get("/menu/{menu_id}", tags=["📜Меню"])
async def get_menu(menu_id: int, session: SessionDep):
  item = await session.get(Menu, menu_id)
  if not item:
    raise HTTPException(status_code=404, detail="Позиция не найдена")
  return item


@app.delete("/menu/{menu_id}", tags=["📜Меню"])
async def delete_order_by_id(menu_id: int, session: SessionDep):
  item = await session.get(Menu, menu_id)
  if not item:
    raise HTTPException(status_code=404, detail="Удалять нечего, ID не найден")
    
  await session.delete(item)
  await session.commit()
  return {"message": f"Элемент {menu_id} успешно удален"}
  

class MenuAddItemSchema(BaseModel):
  title: str

class MenuSchema(MenuAddItemSchema):
  id: int 

@app.post("/menu", tags=["⚙️ Settings"])
async def add_item_to_menu(data: MenuAddItemSchema, session: SessionDep):
  new_menu_item = Menu(
    title=data.title
  )
  session.add(new_menu_item)
  await session.commit()
  return {"ok": True}


@app.get("/categories", tags=["📂 Категории"])
async def show_all_categories(session: SessionDep):
  stmt = select(Category)
  result = await session.execute(stmt)
  return result.scalars().all()

@app.post("/categories", tags=["📂 Категории"])
async def add_categories(new_cat: CategoryCreate, session: SessionDep):
  category_db = Category(name=new_cat.name, description=new_cat.description)
  session.add(category_db)
  await session.commit()
  return {"ok": True, "id": category_db.id}

@app.delete("/categories/{category_id}", tags=["📂 Категории"])
async def delete_category_id(category_id: int, session: SessionDep):
  category = await session.get(Category, category_id)
  if not category:
    raise HTTPException(status_code=404, detail="Категория не найдена")
  
  await session.delete(category)
  await session.commit()
  return {"message": "Категория удалена"}

@app.patch("/categories/{category_id}", tags=["📂 Категории"])
async def update_category(category_id: int, update_data: CategoryUpdate, session: SessionDep):
  category_db = await session.get(Category, category_id)
  if not category_db:
    raise HTTPException(status_code=404, detail="Категория не найдена")
  
  data_dict = update_data.model_dump(exclude_unset=True)

  for key, value in data_dict.items():
    setattr(category_db, key, value)
    
  await session.commit()
  return {"ok": True, "category": category_db}


@app.post("/products", tags=["☕ Продукты"])
async def create_products(data: CreateProduct, session: SessionDep):
  new_product = Product(**data.model_dump())
  session.add(new_product)
  await session.commit()
  await session.refresh(new_product)
  return new_product

@app.get("/show_all_products", tags=["☕ Продукты"])
async def show_products(session: SessionDep):
  statement = select(Product)
  products = await session.execute(statement)
  products = products.scalars().all()
  return products

@app.get("/products/{product_id}", tags=["☕ Продукты"])
async def get_product_id(product_id: int, session: SessionDep):
  product = await session.get(Product, product_id)

  if not product:
    raise HTTPException(status_code=404, detail="Товар не найден")

  return product

@app.patch("/product/{product_id}", tags=["☕ Продукты"])
async def update_product_by_id(session: SessionDep, update_data: ProductUpdate, product_id: int):
  product = await session.get(Product, product_id)
  
  if not product:
    raise HTTPException(status_code=404, detail="Товар не найден")
  
  data_dict = update_data.model_dump(exclude_unset=True)

  for key, value in data_dict.items():
    setattr(product, key, value)

  await session.commit()
  await session.refresh(product)
  return product

@app.delete("/product/{product_id}", tags=["☕ Продукты"])
async def delete_product_by_id(session: SessionDep, product_id: int):
  product = await session.get(Product, product_id)

  if not product:
    raise HTTPException(status_code=404, detail="Товар не найден, удалять нечего")
  
  await session.delete(product)
  await session.commit()
  return {"message": f"Товар с ID {product_id} успешно удален"}

if __name__ == "__main__":
  uvicorn.run("main:app", reload=True)
