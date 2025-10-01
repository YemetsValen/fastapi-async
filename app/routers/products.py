from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Annotated
from sqlalchemy import insert, select, update
from slugify import slugify
from app.backend.db_depends import get_db  # изменили на асинхронную зависимость
from app.schemas import CreateProduct
from app.models.products import Product
from app.models.category import Category

router = APIRouter(prefix='/products', tags=['products'])


@router.post('/create', status_code=status.HTTP_201_CREATED)
async def create_product(
    db: Annotated[AsyncSession, Depends(get_db)], 
    create_product: CreateProduct
):
    """Создание нового товара"""
    await db.execute(insert(Product).values(
        name=create_product.name,
        slug=slugify(create_product.name),
        description=create_product.description,
        price=create_product.price,
        image_url=create_product.image_url,
        stock=create_product.stock,
        category_id=create_product.category,
        rating=0.0
    ))
    await db.commit()
    return {
        'status_code': status.HTTP_201_CREATED,
        'transaction': 'Successful'
    }


@router.get('/all_products')
async def all_products(db: Annotated[AsyncSession, Depends(get_db)]):
    """Получение всех активных товаров с остатком"""
    result = await db.execute(
        select(Product)
        .where(Product.is_active == True)
        .where(Product.stock > 0)
    )
    products = result.scalars().all()
    
    if not products:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='There are no product'
        )
    
    return products


@router.get('/category/{category_slug}')
async def product_by_category(
    db: Annotated[AsyncSession, Depends(get_db)], 
    category_slug: str
):
    """Получение товаров по категории и её подкатегориям"""
    # Находим категорию по slug
    result = await db.execute(select(Category).where(Category.slug == category_slug))
    category = result.scalar_one_or_none()
    
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Category not found'
        )
    
    # Получаем все подкатегории
    result = await db.execute(
        select(Category).where(Category.parent_id == category.id)
    )
    subcategories = result.scalars().all()
    
    # Объединяем основную категорию и подкатегории в один список
    categories = [category] + subcategories
    
    # Получаем ID всех категорий
    category_ids = [cat.id for cat in categories]
    
    # Получаем товары из всех категорий
    result = await db.execute(
        select(Product)
        .where(Product.category_id.in_(category_ids))
        .where(Product.is_active == True)
        .where(Product.stock > 0)
    )
    products = result.scalars().all()
    
    return products


@router.get('/detail/{product_slug}')
async def product_detail(
    db: Annotated[AsyncSession, Depends(get_db)], 
    product_slug: str
):
    """Получение детальной информации о товаре"""
    result = await db.execute(
        select(Product).where(Product.slug == product_slug)
    )
    product = result.scalar_one_or_none()
    
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='There are no product'
        )
    
    return product


@router.put('/update/{product_slug}')
async def update_product(
    db: Annotated[AsyncSession, Depends(get_db)], 
    product_slug: str, 
    update_product: CreateProduct
):
    """Изменение товара"""
    # Проверяем существование товара
    result = await db.execute(
        select(Product).where(Product.slug == product_slug)
    )
    product = result.scalar_one_or_none()
    
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='There is no product found'
        )
    
    await db.execute(
        update(Product)
        .where(Product.slug == product_slug)
        .values(
            name=update_product.name,
            slug=slugify(update_product.name),
            description=update_product.description,
            price=update_product.price,
            image_url=update_product.image_url,
            stock=update_product.stock,
            category_id=update_product.category
        )
    )
    await db.commit()
    
    return {
        'status_code': status.HTTP_200_OK,
        'transaction': 'Product update is successful'
    }


@router.delete('/delete/{product_slug}')
async def delete_product(
    db: Annotated[AsyncSession, Depends(get_db)], 
    product_slug: str
):
    """Мягкое удаление товара (изменение is_active на False)"""
    # Проверяем существование товара
    result = await db.execute(
        select(Product).where(Product.slug == product_slug)
    )
    product = result.scalar_one_or_none()
    
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='There is no product found'
        )
    
    await db.execute(
        update(Product)
        .where(Product.slug == product_slug)
        .values(is_active=False)
    )
    await db.commit()
    
    return {
        'status_code': status.HTTP_200_OK,
        'transaction': 'Product delete is successful'
    }