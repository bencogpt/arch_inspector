import os

from agent_architect.publisher.base import ADRPublisher
from agent_architect.publisher.filesystem import FilesystemPublisher


def get_publisher() -> ADRPublisher:
    impl = os.environ.get("AGENT_ARCH_PUBLISHER", "filesystem").lower()
    if impl == "filesystem":
        root = os.environ.get("AGENT_ARCH_PUBLISH_ROOT", "out")
        return FilesystemPublisher(root=root)
    if impl == "confluence":
        from agent_architect.publisher.confluence import HttpConfluencePublisher

        return HttpConfluencePublisher(
            base_url=os.environ["AGENT_ARCH_CONFLUENCE_URL"],
            token=os.environ["AGENT_ARCH_CONFLUENCE_TOKEN"],
            space_key=os.environ["AGENT_ARCH_CONFLUENCE_SPACE"],
        )
    raise ValueError(f"unknown AGENT_ARCH_PUBLISHER: {impl}")


__all__ = ["ADRPublisher", "FilesystemPublisher", "get_publisher"]
