import os
import json
import webpush.views

original_save_info = webpush.views.save_info

def save_info_wrapper(request):
    try:
        body = request.body.decode('utf-8')
        with open('payload.log', 'w') as f:
            f.write(body)
            f.write("\nAuth: " + str(request.user.is_authenticated))
            f.write("\nUser: " + str(request.user))
    except Exception as e:
        with open('payload.log', 'w') as f:
            f.write("Error: " + str(e))
    return original_save_info(request)

webpush.views.save_info = save_info_wrapper
