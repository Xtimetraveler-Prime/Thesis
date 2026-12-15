#!/usr/bin/env python3
"""Freeze external PMU error-action changes; preserve internal safety handling."""
import hashlib

EM_BLOB="4a7c17cfa356eb7a61a4454975ad0bb8e845d121"

def patch_em(data):
    if hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()!=EM_BLOB:
        raise ValueError("PMU error manager source does not match pinned 2025.2 blob")
    s=data.decode()
    start="static void EmIpiHandler("
    if s.count(start)!=1:
        raise ValueError("EM handler anchor changed")
    a=s.index(start)
    b=s.index("\n/**",a)
    handler=s[a:b]
    first="\t\tcase SET_EM_ACTION:\n"
    last="\t\tcase SEND_ERRORS_OCCURRED:\n"
    declaration="\tu32 RetVal = XST_FAILURE;\n"
    if any(handler.count(k)!=1 for k in (first,last,declaration,"\t\tcase REMOVE_EM_ACTION:\n")):
        raise ValueError("EM mutation cases changed")
    replacement=r"""		/* M08.5 BUILD REVIEW ONLY: no external error policy mutation.
		 * Internal error handling and startup configuration remain intact.
		 */
		case SET_EM_ACTION:
		case REMOVE_EM_ACTION:
			Buf[0] = PERMISSION_DENIED;
			if (XST_SUCCESS !=
					XPfw_IpiWriteResponse(ModPtr, SrcMask, &Buf[0], 1U)) {
				XPfw_Printf(DEBUG_DETAILED,"EM: IPI write resp failed\r\n");
			}
			break;

"""
    handler=handler[:handler.index(first)]+replacement+handler[handler.index(last):]
    handler=handler.replace(declaration,"",1)
    return (s[:a]+handler+s[b:]).encode()
