#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
搜索API
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.core.database import get_db
from app.services.search_service import SearchService
from app.models.schemas import SearchRequest, SearchResponse

router = APIRouter()

@router.post("/semantic", response_model=SearchResponse)
async def semantic_search(
    search_request: SearchRequest,
    db: Session = Depends(get_db)
):
    """语义搜索简历"""
    try:
        search_service = SearchService()
        results = await search_service.semantic_search(
            query=search_request.query,
            limit=search_request.limit,
            filters=search_request.filters,
            db=db
        )
        
        return SearchResponse(
            results=results,
            total=len(results),
            query=search_request.query
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/keyword", response_model=SearchResponse)
async def keyword_search(
    search_request: SearchRequest,
    db: Session = Depends(get_db)
):
    """关键词搜索简历"""
    try:
        search_service = SearchService()
        results = await search_service.keyword_search(
            query=search_request.query,
            limit=search_request.limit,
            filters=search_request.filters,
            db=db
        )
        
        return SearchResponse(
            results=results,
            total=len(results),
            query=search_request.query
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/hybrid", response_model=SearchResponse)
async def hybrid_search(
    search_request: SearchRequest,
    db: Session = Depends(get_db)
):
    """混合搜索（语义+关键词）"""
    try:
        search_service = SearchService()
        results = await search_service.hybrid_search(
            query=search_request.query,
            limit=search_request.limit,
            filters=search_request.filters,
            db=db
        )
        
        return SearchResponse(
            results=results,
            total=len(results),
            query=search_request.query
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/suggestions")
async def get_search_suggestions(
    query: str,
    limit: int = 5,
    db: Session = Depends(get_db)
):
    """获取搜索建议"""
    try:
        search_service = SearchService()
        suggestions = await search_service.get_suggestions(query, limit, db)
        
        return {"suggestions": suggestions}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))