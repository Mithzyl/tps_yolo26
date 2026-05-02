import numpy as np


def get_target_type(result, target_cls):
    result_arr = np.array(result)
    target_mask = result_arr[:, 5] == target_cls
    target = result_arr[target_mask, :4]
    other = result_arr[~target_mask, :4]
    return target, other


def get_enemy(result):
    teammate_cls = 15
    result_arr = np.array(result)
    teammates = result_arr[result_arr[:, 5] == float(teammate_cls)]

    role_cls = [0, 1, 2, 3, 4, 5, 6, 7, 8]
    roles = []
    enemy = []
    for coords in result_arr:
        if int(coords[5]) in role_cls:
            roles.append(coords)


    if len(roles) > 0:
        roles = np.array(roles)
        roles_center = [(roles[:, 0] + roles[:, 2]) / 2, (roles[:, 1] + roles[:, 3]) / 2]

        # print((roles[:, 0] + roles[:, 2]) / 2, (roles[:, 1] + roles[:, 3]))
        print(roles_center)

        # for teammate in teammates:
        #     for center in roles_center:
        #         if center[0] < teammate [0] and center[2] > teammate[2] \
        #             and center[1] <



    # print(result_arr)
    # print(teammates)
    # print(roles_center)

    # for teammate in teammates:
    #     for role in roles:
    #         if role[0] < teammate[0] and role[2] < teammate[2]:
    #             if role[1] > teammate[1] and role[3] < teammate[3]:





def get_nearest_target_distance(
        list_of_result: np.ndarray,
        inputsizeX: int,
        inputsizeY: int,
        yaw: int ) -> tuple[float, float]:
    
    global destination
            
    if list_of_result.size == 0:
        return None, None

    elif list_of_result.shape[0] == 1:
        t = list_of_result[0]
        x_di = (t[0] + t[2]) / 2 - (inputsizeX / 2)
        y_di = ((((t[3] - t[1]) / 100) * yaw) + t[1]) - (inputsizeY / 2)
        return x_di, y_di

    else:
        distances = np.sqrt(np.square((list_of_result[:, 0] + list_of_result[:, 2]) / 2 - (inputsizeX / 2)) +
            np.square((list_of_result[:, 1] + list_of_result[:, 3]) / 2 - (inputsizeY / 2)))
        
        min_index = np.argmin(distances)
        t = list_of_result[min_index]

        x_di = (t[0] + t[2]) / 2 - (inputsizeX / 2)
        y_di = ((((t[3] - t[1]) / 100) * yaw) + t[1]) - (inputsizeY / 2)

        return x_di, y_di

