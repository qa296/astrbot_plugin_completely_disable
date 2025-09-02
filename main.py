import sys
from astrbot.api.event import filter, AstrMessageEvent
from astrbot.api.star import Context, Star, register
from astrbot.api import logger
from astrbot.api import AstrBotConfig

@register("completely_disable", "AstrBot Plugin Developer", "通过黑名单或白名单模式完全禁止某个群聊或用户使用机器人", "1.0.0")
class CompletelyDisablePlugin(Star):
    def __init__(self, context: Context, config: AstrBotConfig):
        super().__init__(context)
        self.config = config

    async def initialize(self):
        """可选择实现异步的插件初始化方法，当实例化该插件类之后会自动调用该方法。"""
        logger.info("完全禁用插件初始化完成")

    def is_disabled(self, event: AstrMessageEvent) -> bool:
        """检查当前消息是否应该被禁用"""
        # 如果启用了管理员绕过且当前用户是管理员，则不禁用
        if self.config.get("admin_bypass", True) and event.is_admin:
            return False
        
        mode = self.config.get("mode", "blacklist")
        disable_list = self.config.get("disable_list", [])
        # 将禁用列表和事件ID全部转换为字符串以进行比较
        disable_list_str = [str(item) for item in disable_list]
        sender_id = str(event.get_sender_id()) if event.get_sender_id() else None
        group_id = str(event.get_group_id()) if event.get_group_id() else None
        
        # 检查发送者或群聊是否在禁用名单中
        target_id = group_id if group_id else sender_id

        if not target_id:
            return False
        
        is_in_list = target_id in disable_list_str

        if mode == "blacklist":
            # 黑名单模式：名单内的无法使用
            return is_in_list
        elif mode == "whitelist":
            # 白名单模式：只有名单内的可以使用
            # 如果白名单为空，则不禁用任何人
            if not disable_list_str:
                return False
            return not is_in_list
        
        return False

    @filter.event_message_type(filter.EventMessageType.ALL, priority=sys.maxsize)
    async def on_all_message(self, event: AstrMessageEvent):
        """处理所有消息事件，检查是否应该禁用"""
        if self.is_disabled(event):
            # 优先停止事件，确保禁用生效
            event.stop_event()
            # 然后再检查是否需要发送提示消息
            if self.config.get("enable_disable_message", False):
                disable_message = self.config.get("disable_message", "您所在的群聊或您的账号已被禁用使用机器人。")
                yield event.plain_result(disable_message)

    @filter.command("disable")
    async def disable_help(self, event: AstrMessageEvent):
        """显示禁用插件帮助信息"""
        mode = self.config.get("mode", "blacklist")
        mode_text = "黑名单" if mode == "blacklist" else "白名单"
        help_text = f"""
完全禁用插件使用说明：

当前模式：{mode_text}
- 黑名单模式：名单内的用户/群聊无法使用机器人
- 白名单模式：只有名单内的用户/群聊可以使用机器人

管理员命令：
/disable add <用户ID/群聊ID> - 添加到禁用名单
/disable remove <用户ID/群聊ID> - 从禁用名单移除
/disable mode <blacklist|whitelist> - 切换禁用模式
/disable bypass <true|false> - 设置管理员绕过
/disable msg <true|false> - 设置是否显示禁用提示
/disable list - 显示当前配置
/disable help - 显示此帮助信息

注意：所有管理命令都需要管理员权限。
        """
        yield event.plain_result(help_text)

    @filter.permission_type(filter.PermissionType.ADMIN)
    @filter.command("disable_add")
    async def add_to_disable_list(self, event: AstrMessageEvent, target_id: str):
        """添加到禁用名单"""
        disable_list = self.config.get("disable_list", [])
        if target_id not in disable_list:
            disable_list.append(target_id)
            self.config["disable_list"] = disable_list
            self.config.save_config()
            mode = self.config.get("mode", "blacklist")
            mode_text = "黑名单" if mode == "blacklist" else "白名单"
            yield event.plain_result(f"已添加 {target_id} 到{mode_text}")
        else:
            yield event.plain_result(f"{target_id} 已经在禁用名单中")

    @filter.permission_type(filter.PermissionType.ADMIN)
    @filter.command("disable_remove")
    async def remove_from_disable_list(self, event: AstrMessageEvent, target_id: str):
        """从禁用名单移除"""
        disable_list = self.config.get("disable_list", [])
        if target_id in disable_list:
            disable_list.remove(target_id)
            self.config["disable_list"] = disable_list
            self.config.save_config()
            mode = self.config.get("mode", "blacklist")
            mode_text = "黑名单" if mode == "blacklist" else "白名单"
            yield event.plain_result(f"已从{mode_text}移除 {target_id}")
        else:
            yield event.plain_result(f"{target_id} 不在禁用名单中")

    @filter.permission_type(filter.PermissionType.ADMIN)
    @filter.command("disable_mode")
    async def set_mode(self, event: AstrMessageEvent, mode: str):
        """设置禁用模式"""
        if mode not in ["blacklist", "whitelist"]:
            yield event.plain_result("无效的模式，请使用 blacklist 或 whitelist")
            return
        
        self.config["mode"] = mode
        self.config.save_config()
        mode_text = "黑名单" if mode == "blacklist" else "白名单"
        yield event.plain_result(f"已设置禁用模式为: {mode_text}")

    @filter.permission_type(filter.PermissionType.ADMIN)
    @filter.command("disable_bypass")
    async def set_admin_bypass(self, event: AstrMessageEvent, bypass: str):
        """设置管理员是否绕过限制"""
        if bypass.lower() not in ["true", "false"]:
            yield event.plain_result("无效的值，请使用 true 或 false")
            return
        
        self.config["admin_bypass"] = bypass.lower() == "true"
        self.config.save_config()
        status = "启用" if self.config["admin_bypass"] else "禁用"
        yield event.plain_result(f"已{status}管理员绕过限制")

    @filter.permission_type(filter.PermissionType.ADMIN)
    @filter.command("disable_msg")
    async def set_disable_message(self, event: AstrMessageEvent, enable: str):
        """设置是否显示禁用提示"""
        if enable.lower() not in ["true", "false"]:
            yield event.plain_result("无效的值，请使用 true 或 false")
            return
        
        self.config["enable_disable_message"] = enable.lower() == "true"
        self.config.save_config()
        status = "启用" if self.config["enable_disable_message"] else "禁用"
        yield event.plain_result(f"已{status}禁用提示消息")

    @filter.permission_type(filter.PermissionType.ADMIN)
    @filter.command("disable_list")
    async def list_config(self, event: AstrMessageEvent):
        """显示当前配置"""
        mode = self.config.get("mode", "blacklist")
        admin_bypass = self.config.get("admin_bypass", True)
        enable_msg = self.config.get("enable_disable_message", True)
        disable_list = self.config.get("disable_list", [])
        
        mode_text = "黑名单" if mode == "blacklist" else "白名单"
        bypass_text = "启用" if admin_bypass else "禁用"
        msg_text = "启用" if enable_msg else "禁用"
        
        config_text = f"""
当前配置：
模式: {mode_text}
管理员绕过: {bypass_text}
禁用提示: {msg_text}

禁用名单: {', '.join(disable_list) if disable_list else '无'}
        """
        yield event.plain_result(config_text)

    async def terminate(self):
        """可选择实现异步的插件销毁方法，当插件被卸载/停用时会调用。"""
        logger.info("完全禁用插件已停止")
