"""Render management API routes."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from datetime import datetime

from ...shared.models.render import RenderJob, RenderStatus, RenderQuality, RenderProfile
from ...shared.services.database_service import DatabaseService
from ...shared.services.render_service import RenderService
from ...shared.database import get_db_session
from ..middleware.mock_auth import requires
from ..middleware.mock_auth import get_current_user
from ..middleware.mode_enforcer import ModeEnforcer
import logging

logger = logging.getLogger(__name__)


router = APIRouter()


async def get_render_service(db_session = Depends(get_db_session)) -> RenderService:
    """Get render service instance."""
    db_service = DatabaseService(db_session)
    return RenderService(db_service)


class RenderRequest(BaseModel):
    """Request model for creating a render job."""
    timeline_id: str = Field(..., description="Timeline ID to render")
    storyboard_id: str = Field(..., description="Storyboard ID")
    case_id: str = Field(..., description="Case ID")
    width: int = Field(default=1920, description="Render width")
    height: int = Field(default=1080, description="Render height")
    fps: int = Field(default=30, description="Frames per second")
    quality: RenderQuality = Field(default=RenderQuality.STANDARD, description="Render quality")
    profile: str = Field(default="neutral", description="Render profile")
    deterministic: bool = Field(default=True, description="Use deterministic rendering")
    seed: Optional[int] = Field(None, description="Random seed for deterministic rendering")
    output_format: str = Field(default="mp4", description="Output format")
    priority: int = Field(default=0, description="Render priority")


class RenderResponse(BaseModel):
    """Response model for render job data."""
    id: str
    timeline_id: str
    storyboard_id: str
    case_id: str
    status: RenderStatus
    priority: int
    created_by: str
    created_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    width: int
    height: int
    fps: int
    quality: RenderQuality
    profile: str
    deterministic: bool
    seed: Optional[int]
    output_format: str
    output_path: str
    file_size_bytes: int
    duration_seconds: float
    render_time_seconds: float
    frames_rendered: int
    total_frames: int
    progress_percentage: float
    error_message: str
    retry_count: int
    max_retries: int
    checksum: str
    golden_frame_checksums: List[str]


class RenderUpdateRequest(BaseModel):
    """Request model for updating a render job."""
    priority: Optional[int] = Field(None, description="Render priority")


@router.post("/", response_model=RenderResponse, status_code=status.HTTP_201_CREATED)
@requires("render_manager")
async def create_render(
    request: RenderRequest,
    current_user: str = Depends(get_current_user),
    mode_enforcer: ModeEnforcer = Depends(),
    render_service: RenderService = Depends(get_render_service)
):
    """Create a new render job."""
    # Check permissions
    if not mode_enforcer.can_create_render(current_user, request.case_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to create render"
        )
    
    # Create render job
    render_job = RenderJob(
        timeline_id=request.timeline_id,
        storyboard_id=request.storyboard_id,
        case_id=request.case_id,
        priority=request.priority,
        created_by=current_user,
        width=request.width,
        height=request.height,
        fps=request.fps,
        quality=request.quality,
        profile=request.profile,
        deterministic=request.deterministic,
        seed=request.seed,
        output_format=request.output_format,
    )
    
    try:
        # Save to database and queue
        created_render = await render_service.create_render_job(
            timeline_id=request.timeline_id,
            storyboard_id=request.storyboard_id,
            case_id=request.case_id,
            width=request.width,
            height=request.height,
            fps=request.fps,
            quality=request.quality,
            profile=request.profile,
            deterministic=request.deterministic,
            seed=request.seed,
            output_format=request.output_format,
            priority=request.priority,
            created_by=current_user
        )
        
        return RenderResponse(
            id=str(created_render.id),
            timeline_id=created_render.timeline_id,
            storyboard_id=created_render.storyboard_id,
            case_id=created_render.case_id,
            status=created_render.status,
            priority=created_render.priority,
            created_by=created_render.created_by,
            created_at=created_render.created_at,
            started_at=created_render.started_at,
            completed_at=created_render.completed_at,
            width=created_render.width,
            height=created_render.height,
            fps=created_render.fps,
            quality=created_render.quality,
            profile=created_render.profile,
            deterministic=created_render.deterministic,
            seed=created_render.seed,
            output_format=created_render.output_format,
            output_path=created_render.output_path,
            file_size_bytes=created_render.file_size_bytes,
            duration_seconds=created_render.duration_seconds,
            render_time_seconds=created_render.render_time_seconds,
            frames_rendered=created_render.frames_rendered,
            total_frames=created_render.total_frames,
            progress_percentage=created_render.progress_percentage,
            error_message=created_render.error_message,
            retry_count=created_render.retry_count,
            max_retries=created_render.max_retries,
            checksum=created_render.checksum,
            golden_frame_checksums=created_render.golden_frame_checksums,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create render job: {str(e)}"
        )


@router.get("/", response_model=List[RenderResponse])
async def list_renders(
    skip: int = 0,
    limit: int = 100,
    status_filter: Optional[RenderStatus] = None,
    case_id_filter: Optional[str] = None,
    current_user: str = Depends(get_current_user),
    mode_enforcer: ModeEnforcer = Depends(),
    render_service: RenderService = Depends(get_render_service)
):
    """List render jobs with optional filtering."""
    # Check permissions
    if not mode_enforcer.can_list_renders(current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to list renders"
        )
    
    try:
        # Get renders from database with filters
        renders = await render_service.list_renders(
            skip=skip,
            limit=limit,
            status_filter=status_filter.value if status_filter else None,
            case_id_filter=case_id_filter,
            user_id=current_user
        )
    except Exception as e:
        logger.error(f"Failed to list renders: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve renders"
        )
    
    return [
        RenderResponse(
                id=str(render.id),
            timeline_id=render.timeline_id,
            storyboard_id=render.storyboard_id,
            case_id=render.case_id,
            status=render.status,
            priority=render.priority,
            created_by=render.created_by,
            created_at=render.created_at,
            started_at=render.started_at,
            completed_at=render.completed_at,
            width=render.width,
            height=render.height,
            fps=render.fps,
            quality=render.quality,
            profile=render.profile,
            deterministic=render.deterministic,
            seed=render.seed,
            output_format=render.output_format,
            output_path=render.output_path,
            file_size_bytes=render.file_size_bytes,
            duration_seconds=render.duration_seconds,
            render_time_seconds=render.render_time_seconds,
            frames_rendered=render.frames_rendered,
            total_frames=render.total_frames,
            progress_percentage=render.progress_percentage,
            error_message=render.error_message,
            retry_count=render.retry_count,
            max_retries=render.max_retries,
            checksum=render.checksum,
            golden_frame_checksums=render.golden_frame_checksums,
        )
        for render in renders
    ]


@router.get("/{render_id}", response_model=RenderResponse)
async def get_render(
    render_id: str,
    current_user: str = Depends(get_current_user),
    mode_enforcer: ModeEnforcer = Depends()
):
    """Get a specific render job by ID."""
    # Check permissions
    if not mode_enforcer.can_view_render(current_user, render_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to view render"
        )
    
    # Call Render Orchestrator service
    try:
        from ...shared.http_client import get_http_client
        from ...shared.config import get_service_url
        
        http_client = await get_http_client()
        render_url = get_service_url("render")
        
        response = await http_client.request_json(
            "GET",
            f"{render_url}/renders/{render_id}",
            timeout=10
        )
        
        # Convert response to RenderResponse object
        render_data = response
        render = RenderResponse(
            id=render_data["render_id"],
            timeline_id=render_data.get("timeline_id"),
            storyboard_id=render_data.get("storyboard_id"),
            case_id="unknown",  # Would come from database
            status=RenderStatus(render_data.get("status", "unknown")),
            priority=0,
            created_by=current_user,
            created_at=render_data.get("created_at"),
            updated_at=render_data.get("created_at"),
            started_at=None,
            completed_at=None,
            width=1920,
            height=1080,
            fps=30,
            quality=RenderQuality.HIGH,
            profile=RenderProfile.NEUTRAL,
            deterministic=True,
            output_path=render_data.get("output_path"),
            file_size=render_data.get("file_size", 0),
            render_time_ms=render_data.get("render_time_ms", 0),
            checksum="",
            golden_frame_checksums=[]
        )
        
        return render
        
    except Exception as e:
        logger.error(f"Failed to get render {render_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to get render: {str(e)}"
        )


@router.get("/cases/{case_id}/renders", response_model=List[RenderResponse])
async def get_case_renders(
    case_id: str,
    current_user: str = Depends(get_current_user),
    mode_enforcer: ModeEnforcer = Depends()
):
    """Get all renders for a specific case."""
    # Check permissions
    if not mode_enforcer.can_view_case(current_user, case_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to view case renders"
        )
    
    # Call Render Orchestrator service
    try:
        from ...shared.http_client import get_http_client
        from ...shared.config import get_service_url
        
        http_client = await get_http_client()
        render_url = get_service_url("render")
        
        response = await http_client.request_json(
            "GET",
            f"{render_url}/cases/{case_id}/renders",
            timeout=10
        )
        
        # Convert response to RenderResponse objects
        renders = []
        for render_data in response.get("renders", []):
            render = RenderResponse(
                id=render_data["render_id"],
                timeline_id=render_data.get("timeline_id"),
                storyboard_id=render_data.get("storyboard_id"),
                case_id=case_id,
                status=RenderStatus(render_data.get("status", "unknown")),
                priority=render_data.get("priority", 0),
                created_by=current_user,
                created_at=render_data.get("created_at"),
                updated_at=render_data.get("created_at"),
                started_at=None,
                completed_at=None,
                width=1920,
                height=1080,
                fps=30,
                quality=RenderQuality.HIGH,
                profile=RenderProfile.NEUTRAL,
                deterministic=True,
                output_path=render_data.get("output_path"),
                file_size=render_data.get("file_size", 0),
                render_time_ms=render_data.get("render_time_ms", 0),
                checksum="",
                golden_frame_checksums=[]
            )
            renders.append(render)
        
        return renders
        
    except Exception as e:
        logger.error(f"Failed to get renders for case {case_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to get case renders: {str(e)}"
        )


@router.put("/{render_id}", response_model=RenderResponse)
async def update_render(
    render_id: str,
    request: RenderUpdateRequest,
    current_user: str = Depends(get_current_user),
    mode_enforcer: ModeEnforcer = Depends(),
    render_service: RenderService = Depends(get_render_service)
):
    """Update a render job."""
    # Check permissions
    if not mode_enforcer.can_edit_render(current_user, render_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to edit render"
        )
    
    try:
        # Get render from database
        render = await render_service.get_render(render_id)
        if not render:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Render not found"
            )
    
    # Check if render can be modified
        if render.status in [RenderStatus.PROCESSING, RenderStatus.COMPLETED]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot modify render in current status"
            )
        
        # Update render
        update_data = request.dict(exclude_unset=True)
        updated_render = await render_service.update_render(render_id, **update_data)
        
        if not updated_render:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Render not found"
            )
        
        return RenderResponse(
            id=str(updated_render.id),
            timeline_id=updated_render.timeline_id,
            storyboard_id=updated_render.storyboard_id,
            case_id=updated_render.case_id,
            status=updated_render.status,
            priority=updated_render.priority,
            created_by=updated_render.created_by,
            created_at=updated_render.created_at,
            started_at=updated_render.started_at,
            completed_at=updated_render.completed_at,
            width=updated_render.width,
            height=updated_render.height,
            fps=updated_render.fps,
            quality=updated_render.quality,
            profile=updated_render.profile,
            deterministic=updated_render.deterministic,
            seed=updated_render.seed,
            output_format=updated_render.output_format,
            output_path=updated_render.output_path,
            file_size_bytes=updated_render.file_size_bytes,
            duration_seconds=updated_render.duration_seconds,
            render_time_seconds=updated_render.render_time_seconds,
            frames_rendered=updated_render.frames_rendered,
            total_frames=updated_render.total_frames,
            progress_percentage=updated_render.progress_percentage,
            error_message=updated_render.error_message,
            retry_count=updated_render.retry_count,
            max_retries=updated_render.max_retries,
            checksum=updated_render.checksum,
            golden_frame_checksums=updated_render.golden_frame_checksums,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update render: {str(e)}"
    )


@router.delete("/{render_id}", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_render(
    render_id: str,
    current_user: str = Depends(get_current_user),
    mode_enforcer: ModeEnforcer = Depends(),
    render_service: RenderService = Depends(get_render_service)
):
    """Cancel a render job."""
    # Check permissions
    if not mode_enforcer.can_cancel_render(current_user, render_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to cancel render"
        )
    
    try:
        # Get render from database
        render = await render_service.get_render(render_id)
        if not render:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Render not found"
            )
        
        # Check if render can be cancelled
        if render.status in [RenderStatus.COMPLETED, RenderStatus.FAILED, RenderStatus.CANCELLED]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot cancel render in current status"
            )
        
        # Cancel render
        success = await render_service.cancel_render(render_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to cancel render"
            )
        
        # Create audit log
        db_service = DatabaseService(await get_db_session())
        await db_service.create_audit_log(
            user_id=current_user,
            action="cancel_render",
            resource_type="render",
            resource_id=render_id,
            details={"status": render.status.value}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to cancel render: {str(e)}"
    )


@router.get("/{render_id}/status", response_model=dict)
async def get_render_status(
    render_id: str,
    current_user: str = Depends(get_current_user),
    mode_enforcer: ModeEnforcer = Depends(),
    render_service: RenderService = Depends(get_render_service)
):
    """Get render job status."""
    # Check permissions
    if not mode_enforcer.can_view_render(current_user, render_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to view render status"
        )
    
    try:
        # Get render from database
        render = await render_service.get_render(render_id)
        if not render:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Render not found"
            )
        
        return {
            "status": render.status.value,
            "progress_percentage": render.progress_percentage,
            "frames_rendered": render.frames_rendered,
            "total_frames": render.total_frames,
            "error_message": render.error_message,
            "render_time_seconds": render.render_time_seconds,
            "started_at": render.started_at.isoformat() if render.started_at else None,
            "completed_at": render.completed_at.isoformat() if render.completed_at else None,
            "retry_count": render.retry_count,
            "max_retries": render.max_retries,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get render status: {str(e)}"
        )


@router.get("/{render_id}/download")
async def download_render(
    render_id: str,
    current_user: str = Depends(get_current_user),
    mode_enforcer: ModeEnforcer = Depends(),
    render_service: RenderService = Depends(get_render_service)
):
    """Download rendered video."""
    # Check permissions
    if not mode_enforcer.can_download_render(current_user, render_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to download render"
        )
    
    try:
        # Get render from database
        render = await render_service.get_render(render_id)
        if not render:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Render not found"
            )
        
        # Check if render is completed
        if render.status != RenderStatus.COMPLETED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Render is not completed"
            )
        
        # Get file data from storage
        file_data = await render_service.get_render_file(render_id)
        
        # Create audit log
        db_service = DatabaseService(await get_db_session())
        await db_service.create_audit_log(
            user_id=current_user,
            action="download_render",
            resource_type="render",
            resource_id=render_id,
            details={"file_size": len(file_data)}
        )
        
        # Return file response
        from fastapi.responses import Response
        return Response(
            content=file_data,
            media_type="video/mp4",
            headers={
                "Content-Disposition": f"attachment; filename=render_{render_id}.{render.output_format}",
                "Content-Length": str(len(file_data)),
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to download render: {str(e)}"
        )


@router.get("/queue/stats", response_model=dict)
async def get_queue_stats(
    current_user: str = Depends(get_current_user),
    mode_enforcer: ModeEnforcer = Depends(),
    render_service: RenderService = Depends(get_render_service)
):
    """Get render queue statistics."""
    # Check permissions
    if not mode_enforcer.can_view_queue_stats(current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to view queue stats"
        )
    
    try:
        # Get queue stats from render service
        stats = await render_service.get_queue_stats()
        
        return {
            "total_jobs": stats.get("total_jobs", 0),
            "queued": stats.get("queued", 0),
            "processing": stats.get("processing", 0),
            "completed": stats.get("completed", 0),
            "failed": stats.get("failed", 0),
            "cancelled": stats.get("cancelled", 0),
            "average_render_time": stats.get("average_render_time", 0),
            "queue_position": stats.get("queue_position", 0),
            "estimated_wait_time": stats.get("estimated_wait_time", 0),
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get queue stats: {str(e)}"
        )
